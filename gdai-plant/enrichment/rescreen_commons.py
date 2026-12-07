"""Rescreen stored Commons evidence; keep older licenses pending schema extension."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from copy import deepcopy
from enrichment.commons_image_candidates import screen

def normalize_license(identifier, url):
    identifier = identifier.lower().strip()
    if identifier == "cc0":
        identifier = "cc0-1.0"
    parsed = urlsplit(url)
    if parsed.scheme not in {"http","https"} or parsed.netloc != "creativecommons.org" or parsed.query or parsed.fragment:
        return None
    if identifier == "cc0-1.0":
        path = "/publicdomain/zero/1.0/"
    else:
        match = re.fullmatch(r"cc-(by|by-sa)-(2\.0|2\.5|3\.0|4\.0)", identifier)
        if not match:
            return None
        path = f"/licenses/{match[1]}/{match[2]}/"
    if not re.fullmatch(re.escape(path.rstrip("/"))+r"(?:/|/deed(?:\.[a-zA-Z-]+)?|/legalcode)?",parsed.path):
        return None
    return identifier,"https://creativecommons.org"+path

def rescreen(file):
    pages=file.get("raw",{}).get("query",{}).get("pages",[])
    infos=pages[0].get("imageinfo",[]) if len(pages)==1 else []
    if not infos:
        return file
    info=deepcopy(infos[0])
    ext=info.get("extmetadata",{})
    normalized=normalize_license(ext.get("License",{}).get("value",""),ext.get("LicenseUrl",{}).get("value",""))
    if normalized:
        identifier,url=normalized
        ext["License"]["value"]=identifier
        ext["LicenseUrl"]["value"]=url
    result=screen(info)
    if normalized and normalized[0].endswith(("-2.0","-2.5")):
        result["reasons"]=[r for r in result["reasons"] if r!="LICENSE_NOT_ALLOWLISTED"]
        result["status"]="SCHEMA_EXTENSION_REQUIRED" if not result["reasons"] else "REJECTED_OR_REVIEW"
    return {**file,**result,"previous_status":file["status"]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): parser.error("Output already exists")
    data=json.loads(args.input.read_text(encoding="utf-8"))
    for entry in data.values():
        entry["files"]=[rescreen(f) for f in entry["files"]]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as fh: json.dump(data,fh,ensure_ascii=False,indent=2)
    from collections import Counter
    print(Counter(f["status"] for p in data.values() for f in p["files"]))
    for statuses in ({"LICENSE_SCREEN_PASSED"},{"LICENSE_SCREEN_PASSED","SCHEMA_EXTENSION_REQUIRED"}):
        print(sorted(statuses),sum(any(f["status"] in statuses for f in p["files"]) for p in data.values()))

if __name__=="__main__":
    main()
