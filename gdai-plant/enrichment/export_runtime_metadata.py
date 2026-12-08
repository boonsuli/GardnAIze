"""Export a compact serving catalogue without raw audit provenance."""
import argparse
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from .botanical_metadata import ROOT

def compact(data):
    schema = json.loads((ROOT/"schemas/plant-metadata-v1.schema.json").read_text())
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    validator.validate(data)
    ids = [p["botanical_id"] for p in data["plants"]]
    if len(ids)!=len(set(ids)):
        raise ValueError("Duplicate botanical identity")
    result = {"schema_version":1,"plants":[dict(p, provenance=[]) for p in data["plants"]]}
    validator.validate(result)
    return result

def export(source, output):
    result = compact(json.loads(source.read_text(encoding="utf-8")))
    payload = json.dumps(result,ensure_ascii=False,separators=(",",":"))+"\n"
    with output.open("x",encoding="utf-8") as fh:
        fh.write(payload)
    return {"plants":len(result["plants"]),"audit_bytes":source.stat().st_size,
            "runtime_bytes":output.stat().st_size}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(export(args.input,args.output),indent=2))

if __name__=="__main__":
    main()
