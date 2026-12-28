"""Select review candidates deterministically; never authorize publication."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

def priority(row):
    if row["status"] not in {"FAVORABLE_PENDING_HUMAN_REVIEW", "REVIEW_REQUIRED"}:
        return 4
    reviews = [row.get(p) for p in ("gemini", "claude")]
    if not all(reviews):
        return 4
    if any(r["taxon_verdict"] == "INCONSISTENT" for r in reviews):
        return 3
    if all(r["taxon_verdict"] == "CONSISTENT" and r["representative"] == "YES" for r in reviews):
        if all(r["cultivar_status"] == "NOT_OBVIOUS" for r in reviews):
            return 0
        if all(r["cultivar_status"] != "SPECIFIC" for r in reviews):
            return 1
    return 2

def consolidate(reports, catalogue):
    expected = {p["botanical_id"]: p["scientific_name"] for p in catalogue}
    if len(expected) != len(catalogue):
        raise ValueError("Duplicate catalogue identity")
    history = defaultdict(list)
    for version, report in enumerate(reports, 1):
        seen = set()
        for row in report["plants"]:
            bid = row["botanical_id"]
            if bid in seen or expected.get(bid) != row["scientific_name"]:
                raise ValueError("Duplicate or mismatched review identity")
            seen.add(bid)
            history[bid].append({"version": f"V{version}", "priority": priority(row), "review": row})
        if version == 1 and seen != set(expected):
            raise ValueError("Incomplete baseline")
    plants = []
    for bid, name in sorted(expected.items()):
        candidates = history[bid]
        best = min(candidates, key=lambda c: c["priority"])
        plants.append({"botanical_id": bid, "scientific_name": name,
                       "priority": f"P{best['priority']}", "selected": best,
                       "history": candidates, "publication_approved": False})
    counts = Counter(p["priority"] for p in plants)
    eligible = counts["P0"] + counts["P1"]
    return {"summary": {"priorities": {f"P{i}": counts[f"P{i}"] for i in range(5)},
                        "total": len(plants), "potentially_eligible": eligible,
                        "publication_approved": 0,
                        "selected_versions": dict(Counter(p["selected"]["version"] for p in plants))},
            "plants": plants}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True)
    for version in ("v1", "v2", "v3"):
        parser.add_argument("--" + version, type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = consolidate([json.loads(p.read_text()) for p in (args.v1, args.v2, args.v3)],
                         json.loads(args.metadata.read_text())["plants"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result["summary"], indent=2))

if __name__ == "__main__":
    main()
