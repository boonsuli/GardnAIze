"""Offline audit of recorded MVP API attempts; not an invoice or spending cap."""
import argparse
import json
from pathlib import Path
from enrichment.prepare_profile_pilot import ROOT


def audit(work: Path):
    attempts = []
    for provider in ("gemini", "claude"):
        for run in sorted(work.glob(f"batch-*/{provider}-run-v*")):
            if not run.is_dir():
                continue
            request = run / "request.json"
            usage = run / "usage.json"
            if not request.exists():
                # Offline replay or incomplete local setup: do not count as a paid call.
                attempts.append({"provider": provider, "run": str(run.relative_to(work)),
                                 "status": "NO_REQUEST_RECORD", "usage": None})
                continue
            metadata = json.loads(request.read_text(encoding="utf-8"))
            counters = json.loads(usage.read_text(encoding="utf-8")) if usage.exists() else None
            attempts.append({"provider": provider, "run": str(run.relative_to(work)),
                             "model": metadata.get("model"),
                             "status": "USAGE_RECORDED" if counters else "USAGE_UNKNOWN",
                             "usage": counters})
    totals = {}
    for item in attempts:
        if item["status"] == "NO_REQUEST_RECORD":
            continue
        key = item["provider"] + "/" + (item.get("model") or "UNKNOWN")
        group = totals.setdefault(key, {"recorded_attempts": 0, "unknown_usage": 0, "counters": {}})
        group["recorded_attempts"] += 1
        if not item["usage"]:
            group["unknown_usage"] += 1
            continue
        for name, value in item["usage"].items():
            if type(value) is int and value >= 0:
                group["counters"][name] = group["counters"].get(name, 0) + value
    return {"scope": "MVP_BATCH_DIRECTORIES_ONLY", "billing_status": "NOT_RECONCILED",
            "api_calls": 0, "totals": totals, "attempts": attempts,
            "limitations": ["Manual chat, external calls and pilot directories are excluded.",
                            "Request records do not prove billing; unknown usage is not zero.",
                            "Provider counters can overlap; do not sum them into a token total.",
                            "Search grounding and other charges require separate billing reconciliation."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, default=ROOT / "data/enrichment/mvp-100")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not args.work.is_dir():
        parser.error("Batch directory does not exist")
    report = json.dumps(audit(args.work), ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
