"""Consolidate independent image reviews offline without approving publication."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from enrichment.image_review import validate

FIELDS = ("taxon_verdict", "representative", "cultivar_status")
FAVORABLE = ("CONSISTENT", "YES", "NOT_OBVIOUS")

def consolidate(shortlist, root):
    rows = []
    for bid, plant in sorted(shortlist.items()):
        folder = root / bid
        row = {"botanical_id": bid, "scientific_name": plant["scientific_name"],
               "candidate_count": len(plant["candidates"])}
        paths = {p: folder / f"{p}-review.json" for p in ("gemini", "claude")}
        if not all(p.is_file() for p in paths.values()):
            row["status"] = "MISSING_REVIEW"
        else:
            try:
                content = (folder / "review-image.jpg").read_bytes()
                digest = hashlib.sha256(content).hexdigest()
                evidence = json.loads((folder / "image-evidence.json").read_text())
                candidate = plant["candidates"][0]
                if digest != evidence["image_sha256"] or any(evidence[k] != candidate[k] for k in ("filename", "original_url", "source_page_url")):
                    raise ValueError("Image evidence mismatch")
                if len(content) > 1_000_000:
                    raise ValueError("JPEG exceeds size limit")
                identity = {"botanical_id": bid, "image_sha256": digest}
                reviews = {p: validate(json.loads(path.read_text()), identity) for p, path in paths.items()}
                row.update(image_sha256=digest, filename=evidence["filename"], size_bytes=len(content))
                for provider, review in reviews.items():
                    row[provider] = {k: review[k] for k in FIELDS}
                row["differences"] = [k for k in FIELDS if reviews["gemini"][k] != reviews["claude"][k]]
                favorable = all(tuple(r[k] for k in FIELDS) == FAVORABLE for r in reviews.values())
                row["status"] = "FAVORABLE_PENDING_HUMAN_REVIEW" if favorable else "REVIEW_REQUIRED"
            except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                row.update(status="INVALID_EVIDENCE", error=str(exc))
        rows.append(row)
    summary = dict(Counter(r["status"] for r in rows))
    summary["TOTAL"] = len(rows)
    summary["DISAGREEMENT"] = sum(bool(r.get("differences")) for r in rows)
    return {"summary": summary, "plants": rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--reviews", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = consolidate(json.loads(args.input.read_text()), args.reviews)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result["summary"], indent=2))
    for row in result["plants"]:
        if row["status"] != "FAVORABLE_PENDING_HUMAN_REVIEW":
            print(row["botanical_id"], row["scientific_name"], row["status"],
                  "Gemini:", row.get("gemini"), "Claude:", row.get("claude"),
                  "Candidates:", row["candidate_count"])

if __name__ == "__main__":
    main()
