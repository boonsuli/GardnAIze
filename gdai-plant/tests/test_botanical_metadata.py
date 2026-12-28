import json
from pathlib import Path
import pytest
from enrichment.botanical_metadata import bootstrap, apply_match, BUNDLE

def test_metadata_bootstrap_preserves_catalogue():
    before = (BUNDLE / "catalogue.json").read_bytes()
    data, mapping = bootstrap()
    original = json.loads(before)
    assert len(data["plants"]) == len(mapping["mappings"]) == len(original) == 78
    assert len({p["botanical_id"] for p in data["plants"]}) == 78
    for p, m, row in zip(data["plants"], mapping["mappings"], original):
        assert p["scientific_name"] == m["scientific_name"] == row["scientific_name"]
        assert m["plant_id"] == row["plant_id"]
        assert m["botanical_id"] == p["botanical_id"]
        assert "features" not in p
    assert (BUNDLE / "catalogue.json").read_bytes() == before

@pytest.mark.parametrize("name,status", [
    ("Acer campestre","EXACT_ACCEPTED"),
    ("Nepeta × faassenii","VERIFIED_HYBRID"),
])
def test_exact_match(name,status):
    data,_ = bootstrap()
    p = next(p for p in data["plants"] if p["scientific_name"] == name)
    apply_match(p,dict(matchType="EXACT",kingdom="Plantae",rank="SPECIES",
        canonicalName=name,status="ACCEPTED",usageKey=123),"https://api.gbif.org/v1/species/match")
    assert p["taxonomy"]["match_status"] == status
    assert p["taxonomy"]["identifiers"]["gbif"] == "123"
    assert p["scientific_name"] == name
    assert p["provenance"][0]["provider"] == "GBIF"

@pytest.mark.parametrize("change", [
    {"status":"SYNONYM"}, {"matchType":"FUZZY"}, {"rank":"GENUS"},
    {"canonicalName":"Acer griseum"}, {"kingdom":"Animalia"}, {"usageKey":None},
])
def test_uncertain_match_requires_review(change):
    data,_ = bootstrap()
    p = data["plants"][0]
    result = dict(matchType="EXACT",kingdom="Plantae",rank="SPECIES",
        canonicalName=p["scientific_name"],status="ACCEPTED",usageKey=123)
    result.update(change)
    apply_match(p,result,"https://api.gbif.org/v1/species/match")
    assert p["taxonomy"]["match_status"] == "REVIEW_REQUIRED"
    assert p["taxonomy"]["identifiers"]["gbif"] is None
