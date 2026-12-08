"""Regression tests for offline metadata release and runtime export."""
import copy
import json
import pytest
from enrichment.botanical_metadata import bootstrap
from enrichment.export_runtime_metadata import compact, export
from enrichment.finalize_plant_metadata import build, require, digest

def test_compact_preserves_all_non_provenance_fields():
    data, _ = bootstrap()
    data["plants"][0]["provenance"] = [{
        "field":"taxonomy","provider":"test",
        "source_url":"https://example.org/evidence",
        "retrieved_at":"2026-12-08T00:00:00Z","raw":{"large":"x"*1000}}]
    before = copy.deepcopy(data)
    result = compact(data)
    assert data == before
    assert len(result["plants"]) == 78
    for original, runtime in zip(data["plants"],result["plants"]):
        assert runtime == dict(original,provenance=[])

def test_compact_rejects_duplicate_identity():
    data,_ = bootstrap()
    data["plants"].append(copy.deepcopy(data["plants"][0]))
    with pytest.raises(ValueError,match="Duplicate"):
        compact(data)

def test_compact_rejects_invalid_schema():
    from jsonschema import ValidationError
    data,_ = bootstrap()
    del data["plants"][0]["scientific_name"]
    with pytest.raises(ValidationError):
        compact(data)

def test_export_no_overwrite(tmp_path):
    data,_ = bootstrap()
    source=tmp_path/"audit.json"
    output=tmp_path/"runtime.json"
    source.write_text(json.dumps(data))
    original=digest(source)
    report=export(source,output)
    assert report["plants"]==78
    assert digest(source)==original
    before=digest(output)
    with pytest.raises(FileExistsError):
        export(source,output)
    assert digest(output)==before

def test_release_no_overwrite(tmp_path):
    output=tmp_path/"existing"
    output.mkdir()
    with pytest.raises(ValueError,match="Output already exists"):
        build(tmp_path,output)

def test_release_missing_inputs(tmp_path):
    output=tmp_path/"release"
    with pytest.raises(FileNotFoundError):
        build(tmp_path,output)
    assert not output.exists()

def test_require_fails_closed():
    with pytest.raises(ValueError,match="invalid"):
        require(False,"invalid")
