"""Rank screened candidates for human review, never approve automatically."""
import argparse
import json
import re
from pathlib import Path
from enrichment.rescreen_commons import rescreen

def tokens(value):
    return re.findall(r"\w+", value.casefold().replace("_", " "))

def rank(plant, file):
    title = " ".join(tokens(file["filename"]))
    names = [plant["scientific_name"]]
    tax = plant["taxonomy"]
    if tax["match_status"] in {"EXACT_ACCEPTED","VERIFIED_HYBRID","VERIFIED_SYNONYM"}:
        names += [tax.get("accepted_name"), *tax.get("synonyms", [])]
    exact = any(" "+ " ".join(tokens(n))+" " in " "+title+" " for n in names if n)
    flags = []
    if not exact: flags.append("TITLE_TAXON_UNCONFIRMED")
    if any(w in title.split() for w in ("herbarium","herbario","illustration","drawing","promotional","cropped","larousse")):
        flags.append("POSSIBLY_UNREPRESENTATIVE")
    if "'" in file["filename"]: flags.append("POSSIBLE_CULTIVAR")
    lic = file["license"]
    priority = 0 if lic == "cc0-1.0" else 2 if lic.startswith("cc-by-sa-") else 1
    return (len(flags), priority, -min(file["width"],file["height"]),file["filename"]), flags

def shortlist(plant, files):
    rows = []
    for original in files:
        f = rescreen(original)
        if f.get("status") != "LICENSE_SCREEN_PASSED" or not f.get("raw"): continue
        key, flags = rank(plant,f)
        rows.append((key,{**f,"review_flags":flags,"review_status":"PENDING"}))
    return [row for _,row in sorted(rows,key=lambda x:x[0])]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("metadata","input","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): parser.error("Output already exists")
    plants=json.loads(args.metadata.read_text(encoding="utf-8"))["plants"]
    images=json.loads(args.input.read_text(encoding="utf-8"))
    report={}
    for p in plants:
        key=p["botanical_id"]
        rows=shortlist(p,images.get(key,{}).get("files",[]))
        report[key]={"scientific_name":p["scientific_name"],"candidates":rows,"selected_filename":None,"review_status":"PENDING"}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as fh:
        json.dump(report,fh,ensure_ascii=False,indent=2)
    print("Plants:",len(report))
    print("Covered:",sum(bool(p["candidates"]) for p in report.values()))
    print("Candidates:",sum(len(p["candidates"]) for p in report.values()))
    print("Approved: 0")
    for p in report.values():
        print(p["scientific_name"],"|",len(p["candidates"]),"|",p["candidates"][0]["filename"] if p["candidates"] else "MISSING")

if __name__=="__main__":
    main()
