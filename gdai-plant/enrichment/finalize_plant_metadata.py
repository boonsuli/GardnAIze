"""Build an offline, schema-validated metadata release from human-approved JPEGs."""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from collections import Counter
from PIL import Image
from jsonschema import Draft202012Validator, FormatChecker
from .botanical_metadata import bootstrap, ROOT
from .commons_image_candidates import LICENSES

VERSIONS = {
    "V1": ("commons-shortlist-v1", "image-review-v1"),
    "V2": ("commons-shortlist-v2-refined", "image-review-v2-refined"),
    "V3": ("commons-shortlist-v3-refined", "image-review-v3-refined"),
}

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def build(staging, output, bundle=ROOT/"models/rf-fr-idf-v1"):
    require(not output.exists(), "Output already exists")
    base, mapping = bootstrap(bundle)
    data = load(staging/"common-names-consolidated-v3/plant-metadata.json")
    rows = load(staging/"image-consolidated-global-v1/selection-report.json")["plants"]
    decisions = load(staging/"human-image-decisions-v1.json")
    expected = {p["botanical_id"]:p["scientific_name"] for p in base["plants"]}
    selected = {p["botanical_id"]:p for p in rows}
    require(len(expected)==len(rows)==len(data["plants"])==78, "Expected 78 plants")
    require({p["botanical_id"]:p["scientific_name"] for p in data["plants"]}==expected, "Catalogue identity mismatch")
    require(set(selected)==set(decisions)==set(expected), "Incomplete review coverage")
    shortlists = {v:load(staging/a/"image-review.json") for v,(a,b) in VERSIONS.items()}
    manifest, sources = [], []
    for p in data["plants"]:
        bid = p["botanical_id"]
        d, row = decisions[bid], selected[bid]
        chosen = row["selected"]
        v, r = chosen["version"], chosen["review"]
        require(row["scientific_name"]==r["scientific_name"]==expected[bid] and r["botanical_id"]==bid, bid+": identity mismatch")
        require(p["image"] is None and all(p["common_names"].values()), bid+": metadata incomplete")
        require(p["taxonomy"]["match_status"] in {"EXACT_ACCEPTED","VERIFIED_SYNONYM","VERIFIED_HYBRID"} and p["taxonomy"]["identifiers"]["gbif"], bid+": taxonomy incomplete")
        require(d["status"]=="APPROVED" and d["visual_checked"] is True and d["license_checked"] is True, bid+": not approved")
        require(all(d[k].strip() for k in ("reviewer","notes","attribution","reviewed_at")), bid+": missing review evidence")
        require(d["version"]==v and d["filename"]==r["filename"], bid+": decision mismatch")
        matches = [c for c in shortlists[v][bid]["candidates"] if c["filename"]==r["filename"]]
        require(len(matches)==1, bid+": ambiguous candidate")
        c = matches[0]
        lic = c["license"].lower()
        require(c["status"]=="LICENSE_SCREEN_PASSED" and lic in LICENSES and c["license_url"].rstrip("/")==LICENSES[lic].rstrip("/"), bid+": license mismatch")
        folder = staging/VERSIONS[v][1]/bid
        path = folder/"review-image.jpg"
        ev = load(folder/"image-evidence.json")
        sha = digest(path)
        require(sha==d["image_sha256"]==r["image_sha256"]==ev["image_sha256"], bid+": hash mismatch")
        require(all(ev[k]==c[k] for k in ("filename","source_page_url","original_url")), bid+": source mismatch")
        size = path.stat().st_size
        require(0<size==r["size_bytes"]<=1_000_000, bid+": size mismatch")
        with Image.open(path) as im:
            width,height = im.size
            require(im.format=="JPEG" and max(im.size)<=1024, bid+": invalid JPEG")
            im.verify()
        key = bid+".jpg"
        p["image"] = dict(image_id=bid+"-image-v1",local_path=key,
            original_url=c["original_url"],source_page_url=c["source_page_url"],
            provider="Wikimedia Commons",author=c["author"],license=lic.upper(),
            license_url=c["license_url"],attribution=d["attribution"],
            commercial_use_allowed=True,modifications=["Resized and converted to JPEG"],
            taxon_match_status="VERIFIED",retrieved_at=c["retrieved_at"],sha256=sha)
        p["provenance"].append(dict(field="image",provider="Wikimedia Commons",
            source_url=c["source_page_url"],retrieved_at=c["retrieved_at"],human_review=d))
        p["quality_status"]="VERIFIED"
        manifest.append(dict(botanical_id=bid,storage_key=key,mime_type="image/jpeg",
            size_bytes=size,width=width,height=height,sha256=sha))
        sources.append((path,key,sha))
    schema = load(ROOT/"schemas/plant-metadata-v1.schema.json")
    Draft202012Validator(schema,format_checker=FormatChecker()).validate(data)
    report = dict(plants=len(expected),approved_images=len(manifest),
        total_image_bytes=sum(m["size_bytes"] for m in manifest),
        taxonomy=dict(Counter(p["taxonomy"]["match_status"] for p in data["plants"])),
        identifiers={k:sum(bool(p["taxonomy"]["identifiers"][k]) for p in data["plants"]) for k in ("gbif","wikidata","ipni","powo")},
        model_retrained=False,independent_botanical_validation=False)
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".metadata-release-",dir=output.parent))
    try:
        (tmp/"images").mkdir()
        for path,key,sha in sources:
            dest=tmp/"images"/key
            shutil.copyfile(path,dest)
            require(digest(dest)==sha,key+": copy mismatch")
        for name,payload in (("plant-metadata.json",data),("model-plant-mapping.json",mapping),
                             ("image-manifest.json",{"schema_version":1,"images":manifest}),
                             ("quality-report.json",report)):
            write(tmp/name,payload)
        require(not output.exists(),"Output already exists")
        tmp.rename(output)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staging",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(build(args.staging,args.output),indent=2))

if __name__=="__main__":
    main()
