"""Read-only RF catalogue bootstrap and conservative GBIF enrichment."""
import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "models/rf-fr-idf-v1"
API = "https://api.gbif.org/v1/species/match"

def bootstrap(bundle=BUNDLE):
    meta = json.loads((bundle / "metadata.json").read_text())
    raw = (bundle / "catalogue.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta["sha256"]["catalogue.json"]:
        raise ValueError("Catalogue checksum mismatch")
    plants, mappings = [], []
    ids, names = set(), set()
    for row in json.loads(raw):
        pid, name = row["plant_id"], row["scientific_name"]
        if pid in ids or name in names:
            raise ValueError("Duplicate catalogue identity")
        ids.add(pid)
        names.add(name)
        ident = f"gdai-plant-{pid:06d}"
        plants.append(dict(botanical_id=ident, scientific_name=name,
            common_names={"fr":None,"en":None},
            taxonomy=dict(accepted_name=None, authorship=None, family=None,
                genus=None, rank=None, match_status="PENDING",
                identifiers=dict(gbif=None,wikidata=None,ipni=None,powo=None),synonyms=[]),
            image=None, provenance=[], quality_status="PENDING"))
        mappings.append(dict(model_id=meta["model_id"],plant_id=pid,
            scientific_name=name,botanical_id=ident))
    return {"schema_version":1,"plants":plants}, {"schema_version":1,"mappings":mappings}

def normalize(name):
    return " ".join((name or "").casefold().split())

def apply_match(plant, result, url):
    tax = plant["taxonomy"]
    exact = (result.get("matchType") == "EXACT"
        and result.get("kingdom") == "Plantae"
        and result.get("rank") == "SPECIES"
        and normalize(result.get("canonicalName")) == normalize(plant["scientific_name"])
        and result.get("status") == "ACCEPTED"
        and result.get("usageKey") is not None)
    if exact:
        tax.update(accepted_name=result["canonicalName"],family=result.get("family"),
            genus=result.get("genus"),rank=result.get("rank"),
            match_status="VERIFIED_HYBRID" if "×" in plant["scientific_name"] else "EXACT_ACCEPTED")
        tax["identifiers"]["gbif"] = str(result["usageKey"])
    else:
        tax["match_status"] = "NOT_FOUND" if result.get("matchType") == "NONE" else "REVIEW_REQUIRED"
        plant["quality_status"] = "REVIEW_REQUIRED"
    plant["provenance"].append(dict(field="taxonomy",provider="GBIF",source_url=url,
        retrieved_at=datetime.now(timezone.utc).isoformat(),raw=result))
    return plant

def lookup(plant):
    url = API + "?" + urlencode(dict(name=plant["scientific_name"],kingdom="Plantae",strict="true"))
    try:
        req = Request(url,headers={"User-Agent":"GardnAIze botanical metadata research/1.0"})
        with urlopen(req,timeout=25) as response:
            result = json.load(response)
        return apply_match(plant,result,url)
    except (OSError, ValueError) as exc:
        plant["taxonomy"]["match_status"] = "LOOKUP_ERROR"
        plant["quality_status"] = "REVIEW_REQUIRED"
        plant["provenance"].append(dict(field="taxonomy",provider="GBIF",source_url=url,
            retrieved_at=datetime.now(timezone.utc).isoformat(),error=str(exc)))
        return plant

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online",action="store_true")
    parser.add_argument("--limit",type=int,default=5)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    if not 1 <= args.limit <= 78:
        parser.error("limit must be between 1 and 78")
    data,mapping = bootstrap()
    if args.online:
        for plant in data["plants"][:args.limit]:
            lookup(plant)
            time.sleep(.35)
    args.output.mkdir(parents=True,exist_ok=True)
    for name,payload in (("plant-metadata.json",data),("model-plant-mapping.json",mapping)):
        with (args.output/name).open("x",encoding="utf-8") as fh:
            json.dump(payload,fh,ensure_ascii=False,indent=2)
            fh.write("\n")
    print("Catalogue entries:",len(data["plants"]))
    from collections import Counter
    print(dict(Counter(p["taxonomy"]["match_status"] for p in data["plants"])))

if __name__ == "__main__":
    main()
