"""Prepare one alternative per unresolved plant, without network or paid calls."""
import argparse
import json
from pathlib import Path

def prepare(shortlist, report):
    selected = {}
    missing = []
    for row in report["plants"]:
        if row["status"] != "REVIEW_REQUIRED":
            continue
        g, c = row["gemini"], row["claude"]
        if all(r["taxon_verdict"] == "CONSISTENT" and r["representative"] == "YES" and r["cultivar_status"] != "SPECIFIC" for r in (g,c)):
            continue
        bid = row["botanical_id"]
        plant = shortlist[bid]
        candidates = plant["candidates"]
        if not candidates or candidates[0]["filename"] != row["filename"]:
            raise ValueError(f"Original candidate mismatch: {bid}")
        alternatives = [x for x in candidates[1:] if x["filename"] != row["filename"]]
        if not alternatives:
            missing.append({"botanical_id":bid,"scientific_name":plant["scientific_name"]})
            continue
        selected[bid] = {**plant, "candidates": [alternatives[0]], "selected_filename": None, "review_status": "PENDING"}
    return selected, missing

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    selected, missing = prepare(json.loads(a.input.read_text()), json.loads(a.report.read_text()))
    a.output.mkdir(parents=True, exist_ok=False)
    for name, data in (("image-review.json",selected),("missing-alternatives.json",missing)):
        with (a.output/name).open("x",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
    for bid, plant in selected.items():
        print(bid, plant["scientific_name"], plant["candidates"][0]["filename"])
    print("Selected:",len(selected))
    print("Missing:",len(missing))

if __name__ == "__main__":
    main()
