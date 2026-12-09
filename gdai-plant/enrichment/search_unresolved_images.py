"""Target unresolved image reviews; retain new Commons evidence for inspection."""
import argparse
import json
import time
from pathlib import Path
from enrichment.commons_search import search
from enrichment.commons_image_candidates import lookup
from enrichment.shortlist_commons import shortlist, tokens

def usable(row):
    if row["status"] not in {"REVIEW_REQUIRED","FAVORABLE_PENDING_HUMAN_REVIEW"}:
        return False
    return all(r["taxon_verdict"]=="CONSISTENT" and r["representative"]=="YES" and r["cultivar_status"]!="SPECIFIC" for r in (row["gemini"],row["claude"]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("metadata","v1","v2","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--online",action="store_true")
    p.add_argument("--limit",type=int,default=5)
    a=p.parse_args()
    if a.output.exists() or not 1<=a.limit<=78:
        p.error("Output exists or invalid limit")
    plants=json.loads(a.metadata.read_text())["plants"]
    reports=[json.loads(path.read_text())["plants"] for path in (a.v1,a.v2)]
    rows={}
    for report in reports:
        for r in report:
            rows.setdefault(r["botanical_id"],[]).append(r)
    targets=[plant for plant in plants if not any(usable(r) for r in rows[plant["botanical_id"]])]
    targets.sort(key=lambda plant: (not any(r.get("claude",{}).get("taxon_verdict")=="INCONSISTENT" for r in rows[plant["botanical_id"]][-1:]),plant["botanical_id"]))
    print("Unresolved:",len(targets))
    result={}
    for plant in targets[:a.limit]:
        bid=plant["botanical_id"]
        name=plant["scientific_name"]
        print(bid,name)
        if not a.online: continue
        tax=plant["taxonomy"]
        names=[name]
        if tax["match_status"] in {"VERIFIED_SYNONYM","EXACT_ACCEPTED","VERIFIED_HYBRID"}:
            names.extend([tax.get("accepted_name"),*tax.get("synonyms",[])])
        seen={r.get("filename","").replace("_"," ").casefold() for r in rows[bid]}
        files=[]
        evidence=[]
        errors=[]
        for query in dict.fromkeys(n for n in names if n):
            try:
                url,raw=search(query,20)
                evidence.append({"url":url,"raw":raw})
                hits=raw.get("query",{}).get("search",[])
                hits=sorted(hits,key=lambda h: (" ".join(tokens(query)) not in " ".join(tokens(h["title"])),bool(set(tokens(h["title"])) & {"fruit","seed","bud","closeup","herbarium","butterfly","hummingbird","promotional","illustration","leaves"})))
                for hit in hits:
                    filename=hit["title"].removeprefix("File:")
                    key=filename.replace("_"," ").casefold()
                    if key in seen: continue
                    seen.add(key)
                    try:
                        files.append(lookup(filename))
                    except (OSError,ValueError,KeyError) as exc:
                        errors.append({"filename":filename,"error":str(exc)})
                    time.sleep(.6)
                    if len(files)>=8: break
            except (OSError,ValueError,KeyError) as exc:
                errors.append({"query":query,"error":str(exc)})
            if len(files)>=8: break
            time.sleep(.6)
        candidates=shortlist(plant,files)
        result[bid]={"scientific_name":name,"candidates":candidates,"selected_filename":None,"review_status":"PENDING","search_evidence":evidence,"search_errors":errors,"raw_candidates":files}
        print("Eligible:",len(candidates))
    if a.online:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with a.output.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
        print("Covered:",sum(bool(r["candidates"]) for r in result.values()),"/",len(result))
    else:
        print("Dry run: no network requests")

if __name__=="__main__":
    main()
