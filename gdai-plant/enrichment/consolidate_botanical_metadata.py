"""Consolidate saved GBIF evidence without changing the RF catalogue."""
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from enrichment.botanical_metadata import bootstrap, normalize

def resolve(plant):
    records = [p for p in plant["provenance"] if p["provider"] == "GBIF" and p["field"] == "taxonomy" and "raw" in p]
    if not records:
        return
    r = records[-1]["raw"]
    name = plant["scientific_name"]
    tax = plant["taxonomy"]
    if not (r.get("matchType") == "EXACT" and r.get("rank") == "SPECIES" and r.get("kingdom") == "Plantae" and r.get("confidence") == 100):
        return
    full = r.get("scientificName", "")
    hybrid = ("×" in name and normalize(r.get("canonicalName")) == normalize(name.replace("×",""))
              and normalize(full).startswith(normalize(name) + " "))
    if r.get("status") == "ACCEPTED" and r.get("usageKey") and (hybrid or normalize(r.get("canonicalName")) == normalize(name)):
        tax.update(accepted_name=name if hybrid else r["canonicalName"], family=r.get("family"), genus=r.get("genus"), rank=r["rank"], match_status="VERIFIED_HYBRID" if "×" in name else "EXACT_ACCEPTED")
        tax["identifiers"]["gbif"] = str(r["usageKey"])
        if normalize(full).startswith(normalize(name)+" "):
            tax["authorship"] = full[len(name):].strip()
        plant["quality_status"] = "PENDING"
    # Synonyms deliberately remain under review until accepted records are checked.

def fetch(url):
    with urlopen(Request(url, headers={"User-Agent":"GardnAIze botanical metadata research/1.0"}),timeout=25) as response:
        return json.load(response)

def names(plant):
    key = plant["taxonomy"]["identifiers"]["gbif"]
    if not key or plant["taxonomy"]["match_status"] not in {"EXACT_ACCEPTED","VERIFIED_HYBRID","VERIFIED_SYNONYM"}:
        return
    import time
    candidates = {"fr":set(),"en":set()}
    evidence = []
    for offset in range(0,1000,100):
        url = f"https://api.gbif.org/v1/species/{key}/vernacularNames?limit=100&offset={offset}"
        page = fetch(url)
        evidence.append(dict(field="common_names",provider="GBIF",source_url=url,retrieved_at=datetime.now(timezone.utc).isoformat(),raw=page))
        for row in page.get("results",[]):
            lang = {"fra":"fr","fre":"fr","fr":"fr","eng":"en","en":"en"}.get(row.get("language"))
            value = row.get("vernacularName")
            if lang and isinstance(value,str) and value.strip():
                candidates[lang].add(value.strip())
        if page.get("endOfRecords") or not page.get("results"):
            break
        time.sleep(.35)
    plant["provenance"].extend(evidence)
    for lang, values in candidates.items():
        # Never choose arbitrarily between conflicting vernacular names.
        if len(values) == 1:
            plant["common_names"][lang] = next(iter(values))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--online-names",action="store_true")
    parser.add_argument("--limit",type=int,default=5)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new path")
    data = json.loads(args.input.read_text(encoding="utf-8"))
    expected,mapping = bootstrap()
    if [(p["botanical_id"],p["scientific_name"]) for p in data["plants"]] != [(p["botanical_id"],p["scientific_name"]) for p in expected["plants"]]:
        raise ValueError("Input catalogue identity mismatch")
    if not 1 <= args.limit <= len(data["plants"]):
        parser.error("Invalid limit")
    for p in data["plants"]:
        resolve(p)
    if args.online_names:
        import time
        for p in data["plants"][:args.limit]:
            try:
                names(p)
            except (OSError,ValueError) as exc:
                print(p["scientific_name"], "lookup error:", exc)
            time.sleep(.35)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as fh:
        json.dump(data,fh,ensure_ascii=False,indent=2)
        fh.write("\n")
    from collections import Counter
    print(Counter(p["taxonomy"]["match_status"] for p in data["plants"]))
    for lang in ("fr","en"):
        print(lang, sum(bool(p["common_names"][lang]) for p in data["plants"]))

if __name__ == "__main__":
    main()
