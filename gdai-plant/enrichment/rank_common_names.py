"""Rank sourced vernacular names; retain all evidence for review."""
import argparse
import json
import unicodedata
from pathlib import Path
from enrichment.consolidate_botanical_metadata import names

LANG = {"fra":"fr","fre":"fr","fr":"fr","eng":"en","en":"en"}
PRIORITY = {"fr":("taxref","iucn red list vascular plants (2018, metropolitan france)","catalogue of life","grin taxonomy","integrated taxonomic information system"),
            "en":("united kingdom species inventory","catalogue of life","grin taxonomy","integrated taxonomic information system","taxref")}

def normalize_name(value):
    value = value.casefold().replace("’","'").replace("-"," ")
    return " ".join("".join(c for c in unicodedata.normalize("NFKD",value) if not unicodedata.combining(c)).split())

def candidates(plant, lang):
    groups = {}
    for evidence in plant["provenance"]:
        if evidence.get("field") != "common_names" or evidence.get("provider") != "GBIF":
            continue
        for row in evidence.get("raw",{}).get("results",[]):
            if LANG.get(row.get("language")) != lang:
                continue
            source = row.get("source") or ""
            for value in (row.get("vernacularName") or "").split(","):
                value = value.strip()
                if not value:
                    continue
                group = groups.setdefault(normalize_name(value), {"variants":set(),"sources":set()})
                group["variants"].add(value)
                if source:
                    group["sources"].add(source)
    result = []
    for key, group in groups.items():
        sources = sorted(group["sources"])
        priority = max((len(PRIORITY[lang])-i for i,p in enumerate(PRIORITY[lang]) if any(s.casefold().startswith(p) for s in sources)),default=0)
        display = sorted(group["variants"],key=lambda v:(-sum(ord(c)>127 for c in v),v!=v.lower(),v))[0]
        result.append(dict(name=display,sources=sources,variants=sorted(group["variants"]),priority=priority,support=len(sources),key=key))
    return sorted(result,key=lambda r:(-r["priority"],-r["support"],r["key"]))

def rank(plant):
    report = {}
    for lang in ("fr","en"):
        rows = candidates(plant,lang)
        report[lang] = rows
        # A tie is not evidence for a preferred name.
        if rows and rows[0]["priority"] and (len(rows)==1 or (rows[0]["priority"],rows[0]["support"]) != (rows[1]["priority"],rows[1]["support"])):
            plant["common_names"][lang] = rows[0]["name"]
        elif rows:
            plant["common_names"][lang] = None
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--online",action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output directory already exists")
    data = json.loads(args.input.read_text(encoding="utf-8"))
    report = {}
    import time
    for p in data["plants"]:
        if args.online and not any(e.get("field")=="common_names" and e.get("provider")=="GBIF" for e in p["provenance"]):
            try:
                names(p)
            except (OSError,ValueError) as exc:
                print(p["scientific_name"],str(exc))
            time.sleep(.35)
        report[p["botanical_id"]] = rank(p)
    args.output.mkdir(parents=True,exist_ok=False)
    for filename,obj in (("plant-metadata.json",data),("common-name-candidates.json",report)):
        with (args.output/filename).open("x",encoding="utf-8") as fh:
            json.dump(obj,fh,ensure_ascii=False,indent=2)
    for lang in ("fr","en"):
        print(lang,sum(bool(p["common_names"][lang]) for p in data["plants"]),"/",len(data["plants"]))

if __name__=="__main__":
    main()
