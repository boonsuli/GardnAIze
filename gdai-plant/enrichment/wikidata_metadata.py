"""Find Wikidata taxa by exact GBIF identifier; collect sourced media candidates."""
import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from enrichment.botanical_metadata import normalize

def fetch(url):
    req = Request(url, headers={"User-Agent":"GardnAIze botanical metadata research/1.0 (https://github.com/boonsuli/GardnAIze)", "Accept":"application/sparql-results+json, application/json"})
    with urlopen(req, timeout=60) as response:
        return json.load(response)

def values(entity, prop):
    return [c["mainsnak"]["datavalue"]["value"] for c in entity.get("claims",{}).get(prop,[]) if c.get("rank")!="deprecated" and c.get("mainsnak",{}).get("snaktype")=="value"]

def enrich(plant, entities):
    tax = plant["taxonomy"]
    key = tax["identifiers"]["gbif"]
    accepted = tax.get("accepted_name") or plant["scientific_name"]
    def canonical(s):
        return normalize(s.replace("×",""))
    matches = [e for e in entities if key in values(e,"P846") and any(isinstance(n,str) and canonical(n)==canonical(accepted) for n in values(e,"P225"))]
    if len(matches)!=1:
        return {"status":"REVIEW_REQUIRED","candidates":[e.get("id") for e in entities]}
    e = matches[0]
    qid = e["id"]
    tax["identifiers"]["wikidata"] = qid
    for prop, field in (("P961","ipni"),("P5037","powo")):
        v = set(x for x in values(e,prop) if isinstance(x,str))
        if len(v)==1 and not tax["identifiers"][field]:
            tax["identifiers"][field] = next(iter(v))
    plant["provenance"].append(dict(field="taxonomy",provider="Wikidata",source_url="https://www.wikidata.org/wiki/"+qid,retrieved_at=datetime.now(timezone.utc).isoformat(),raw=e))
    # Labels and aliases are candidates, not verified vernacular names.
    return {"status":"MATCHED","qid":qid,"labels":e.get("labels",{}),"aliases":e.get("aliases",{}),"images":values(e,"P18"),"commons_categories":values(e,"P373")}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--online",action="store_true")
    parser.add_argument("--limit",type=int,default=5)
    args=parser.parse_args()
    if args.output.exists(): parser.error("Output already exists")
    data=json.loads(args.input.read_text(encoding="utf-8"))
    if not 1<=args.limit<=len(data["plants"]): parser.error("Invalid limit")
    report={}
    selected=[p for p in data["plants"] if p["taxonomy"]["identifiers"]["gbif"]][:args.limit]
    if args.online:
        for start in range(0,len(selected),10):
            batch=selected[start:start+10]
            keys=[p["taxonomy"]["identifiers"]["gbif"] for p in batch]
            if not all(re.fullmatch(r"[0-9]+",k) for k in keys): raise ValueError("Invalid GBIF key")
            query='SELECT DISTINCT ?item ?gbif WHERE { VALUES ?gbif { '+ ' '.join(json.dumps(k) for k in keys)+' } ?item wdt:P846 ?gbif . }'
            url="https://query.wikidata.org/sparql?"+urlencode({"query":query,"format":"json"})
            rows=fetch(url)["results"]["bindings"]
            bykey={}
            for r in rows:
                qid=r["item"]["value"].rsplit("/",1)[-1]
                if re.fullmatch(r"Q[0-9]+",qid): bykey.setdefault(r["gbif"]["value"],set()).add(qid)
            ids=sorted(set().union(*bykey.values())) if bykey else []
            entities={}
            for i in range(0,len(ids),20):
                url="https://www.wikidata.org/w/api.php?"+urlencode({"action":"wbgetentities","ids":"|".join(ids[i:i+20]),"props":"claims|labels|aliases","languages":"fr|en","format":"json"})
                entities.update(fetch(url)["entities"])
                time.sleep(.5)
            for p in batch:
                key=p["taxonomy"]["identifiers"]["gbif"]
                report[p["botanical_id"]]=enrich(p,[entities[q] for q in sorted(bykey.get(key,[])) if q in entities])
            time.sleep(1)
    args.output.mkdir(parents=True,exist_ok=False)
    for filename,obj in (("plant-metadata.json",data),("wikidata-candidates.json",report)):
        with (args.output/filename).open("x",encoding="utf-8") as fh: json.dump(obj,fh,ensure_ascii=False,indent=2)
    from collections import Counter
    print(Counter(r["status"] for r in report.values()))
    print("Wikidata IDs:",sum(bool(p["taxonomy"]["identifiers"]["wikidata"]) for p in data["plants"]))

if __name__=="__main__":
    main()
