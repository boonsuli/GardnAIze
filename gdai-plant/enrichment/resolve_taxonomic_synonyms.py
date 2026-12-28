"""Resolve five documented GBIF synonym cases; offline by default."""
import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from enrichment.botanical_metadata import bootstrap
from enrichment.consolidate_botanical_metadata import fetch

CASES = {
    "Anemone hupehensis": (3033229, 9677963, "SPECIES", "Eriocapitella hupehensis"),
    "Bergenia cordifolia": (5567698, 5567694, "SPECIES", "Bergenia crassifolia"),
    "Pennisetum alopecuroides": (2706156, 5671747, "SPECIES", "Cenchrus alopecuroides"),
    "Stipa tenuissima": (2703611, 5289833, "SPECIES", "Nassella tenuissima"),
    "Waldsteinia ternata": (2986317, 11844792, "SUBSPECIES", "Geum ternatum subsp. ternatum"),
}
NAMES = {
    "Anemone hupehensis": {"fr": ("Anémone d'automne", "TAXREF"), "en": ("Japanese Thimbleweed", "Catalogue of Life")},
    "Bergenia cordifolia": {"fr": ("Bergénia à feuilles épaisses", "TAXREF"), "en": ("Heartleaf Bergenia", "Catalogue of Life")},
    "Pennisetum alopecuroides": {"fr": ("Cenchrus faux vulpin", "TAXREF"), "en": ("Black Fountaingrass", "TAXREF")},
    "Stipa tenuissima": {"fr": ("Cheveux d'Ange", "Catalogue of Life"), "en": ("Mexican feather grass", "Catalogue of Life")},
}
BASE = "https://api.gbif.org/v1/species/"

def verify(name, synonym, accepted, parent=None):
    sid, aid, rank, accepted_name = CASES[name]
    if not (synonym.get("key") == sid and synonym.get("canonicalName") == name
            and synonym.get("rank") == "SPECIES"
            and synonym.get("taxonomicStatus") in {"SYNONYM", "HETEROTYPIC_SYNONYM", "HOMOTYPIC_SYNONYM"}
            and synonym.get("acceptedKey") == aid
            and accepted.get("key") == aid and accepted.get("rank") == rank
            and accepted.get("taxonomicStatus") == "ACCEPTED"
            and synonym.get("accepted") == accepted.get("scientificName")
            and all(r.get("kingdom") == "Plantae" and r.get("issues") == [] for r in (synonym, accepted))
            and synonym.get("family") == accepted.get("family")
            and accepted.get("family") and accepted.get("genus")):
        raise ValueError("Synonym evidence mismatch")
    if rank == "SUBSPECIES":
        if not (accepted.get("scientificName") == accepted_name
                and parent and parent.get("key") == accepted.get("speciesKey") == synonym.get("speciesKey") == 5370006
                and parent.get("canonicalName") == "Geum ternatum"
                and parent.get("rank") == "SPECIES" and parent.get("taxonomicStatus") == "ACCEPTED"
                and parent.get("kingdom") == "Plantae" and parent.get("issues") == []):
            raise ValueError("Parent species evidence mismatch")
    elif accepted.get("canonicalName") != accepted_name:
        raise ValueError("Accepted name mismatch")
    return dict(accepted_name=accepted_name, authorship=accepted.get("authorship") or None,
                family=accepted["family"], genus=accepted["genus"], rank=rank,
                match_status="VERIFIED_SYNONYM", synonyms=[name])

def record(plant, field, url, raw):
    plant["provenance"].append(dict(field=field, provider="GBIF", source_url=url,
        retrieved_at=datetime.now(timezone.utc).isoformat(), raw=raw))

def resolve(plant):
    name = plant["scientific_name"]
    sid, aid, rank, _ = CASES[name]
    def get(key):
        url = BASE + str(key)
        raw = fetch(url)
        record(plant, "taxonomy_synonym_resolution", url, raw)
        return raw
    synonym, accepted = get(sid), get(aid)
    parent = get(5370006) if rank == "SUBSPECIES" else None
    if name == "Anemone hupehensis":
        other = get(7865168)
        if other.get("canonicalName") != name or other.get("acceptedKey") != aid:
            raise ValueError("Homonym target mismatch")
    update = verify(name, synonym, accepted, parent)
    plant["taxonomy"].update(update)
    plant["taxonomy"]["identifiers"]["gbif"] = str(aid)
    plant["quality_status"] = "PENDING"
    wanted = NAMES.get(name, {})
    if not wanted:
        return
    for offset in range(0, 1000, 100):
        url = BASE + f"{aid}/vernacularNames?limit=100&offset={offset}"
        page = fetch(url)
        record(plant, "common_names", url, page)
        for row in page.get("results", []):
            lang = {"fra":"fr","fre":"fr","fr":"fr","eng":"en","en":"en"}.get(row.get("language"))
            if lang in wanted and row.get("taxonKey") == aid and (row.get("vernacularName"), row.get("source")) == wanted[lang]:
                if not plant["common_names"].get(lang):
                    plant["common_names"][lang] = wanted[lang][0]
            elif lang == "fr" and name == "Bergenia cordifolia" and row.get("taxonKey") == aid and row.get("source") == "TAXREF" and wanted["fr"][0] in [x.strip() for x in row.get("vernacularName","").split(",")]:
                if not plant["common_names"].get("fr"):
                    plant["common_names"]["fr"] = wanted["fr"][0]
        if page.get("endOfRecords") or not page.get("results"):
            break

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    expected, _ = bootstrap()
    if [(p["botanical_id"], p["scientific_name"]) for p in data["plants"]] != [(p["botanical_id"], p["scientific_name"]) for p in expected["plants"]]:
        raise ValueError("Catalogue identity mismatch")
    targets = [p for p in data["plants"] if p["scientific_name"] in CASES and p["taxonomy"]["match_status"] == "REVIEW_REQUIRED"]
    print("Targets:", [p["scientific_name"] for p in targets])
    if not args.online:
        return
    if args.output.exists():
        parser.error("Output directory already exists")
    errors = []
    for plant in targets:
        try:
            resolve(plant)
        except (OSError, ValueError, KeyError) as exc:
            errors.append({"scientific_name": plant["scientific_name"], "error": str(exc)})
    summary = {"taxonomy": dict(Counter(p["taxonomy"]["match_status"] for p in data["plants"])),
               "common_names": {lang: sum(bool(p["common_names"][lang]) for p in data["plants"]) for lang in ("fr","en")},
               "errors": errors}
    args.output.mkdir(parents=True, exist_ok=False)
    for name, value in (("plant-metadata.json", data), ("resolution-report.json", summary)):
        with (args.output / name).open("x", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
