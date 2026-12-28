"""Search alternative Commons files, preserving evidence and requiring visual review."""
import argparse
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from enrichment.commons_image_candidates import lookup
from enrichment.rescreen_commons import rescreen

ELIGIBLE = {"LICENSE_SCREEN_PASSED", "SCHEMA_EXTENSION_REQUIRED"}

def search(name, limit):
    url = "https://commons.wikimedia.org/w/api.php?" + urlencode({
        "action":"query", "list":"search", "srnamespace":6,
        "srsearch":'"'+name+'" filetype:bitmap', "srlimit":limit,
        "format":"json", "formatversion":2, "maxlag":5})
    req = Request(url, headers={"User-Agent":"GardnAIze botanical metadata research/1.0 (https://github.com/boonsuli/GardnAIze)"})
    with urlopen(req, timeout=40) as response:
        raw = json.load(response)
    if "error" in raw:
        raise ValueError(str(raw["error"]))
    return url, raw

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--files-per-plant", type=int, default=5)
    args = parser.parse_args()
    if args.output.exists(): parser.error("Output already exists")
    if not 1 <= args.limit <= 78 or not 1 <= args.files_per_plant <= 20:
        parser.error("Invalid limit")
    plants = json.loads(args.metadata.read_text(encoding="utf-8"))["plants"]
    report = json.loads(args.input.read_text(encoding="utf-8"))
    missing = [p for p in plants if not any(f["status"] in ELIGIBLE for f in report.get(p["botanical_id"],{}).get("files",[]))]
    print("Uncovered plants:",len(missing))
    for plant in missing[:args.limit]:
        key = plant["botanical_id"]
        entry = report.setdefault(key, {"qid":None,"files":[],"commons_categories":[]})
        name = plant["scientific_name"]
        print("Searching:",name)
        if not args.online: continue
        try:
            url, raw = search(name, min(20,args.files_per_plant*3))
            entry.setdefault("search_evidence",[]).append({"url":url,"raw":raw})
            seen = {f["filename"].replace("_"," ") for f in entry["files"]}
            count = 0
            for hit in raw.get("query",{}).get("search",[]):
                filename = hit["title"].removeprefix("File:")
                if filename.replace("_"," ") in seen: continue
                seen.add(filename.replace("_"," "))
                try:
                    candidate = rescreen(lookup(filename))
                    candidate["discovery_method"] = "COMMONS_TEXT_SEARCH"
                    candidate["search_name"] = name
                    entry["files"].append(candidate)
                except (OSError,ValueError) as exc:
                    entry["files"].append({"filename":filename,"status":"LOOKUP_ERROR","error":str(exc)})
                count += 1
                time.sleep(.6)
                if count >= args.files_per_plant: break
        except (OSError,ValueError) as exc:
            entry.setdefault("search_errors",[]).append(str(exc))
        time.sleep(.6)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as fh:
        json.dump(report,fh,ensure_ascii=False,indent=2)
    covered = sum(any(f["status"] in ELIGIBLE for f in report.get(p["botanical_id"],{}).get("files",[])) for p in plants)
    print("Potential coverage:",covered,"/",len(plants))

if __name__ == "__main__":
    main()
