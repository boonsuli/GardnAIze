import pytest
from enrichment.resolve_taxonomic_synonyms import CASES, verify

def evidence(name):
    sid, aid, rank, accepted_name = CASES[name]
    common = dict(kingdom="Plantae", family="Testaceae", genus="Test", issues=[])
    synonym = dict(common, key=sid, canonicalName=name, rank="SPECIES",
                   taxonomicStatus="HETEROTYPIC_SYNONYM", acceptedKey=aid,
                   accepted=accepted_name, speciesKey=5370006 if rank == "SUBSPECIES" else aid)
    accepted = dict(common, key=aid, canonicalName=accepted_name, scientificName=accepted_name,
                    rank=rank, taxonomicStatus="ACCEPTED", speciesKey=synonym["speciesKey"])
    parent = dict(common, key=5370006, canonicalName="Geum ternatum",
                  rank="SPECIES", taxonomicStatus="ACCEPTED")
    return synonym, accepted, parent

@pytest.mark.parametrize("name", list(CASES))
def test_verified_cases(name):
    result = verify(name, *evidence(name))
    assert result["match_status"] == "VERIFIED_SYNONYM"
    assert result["synonyms"] == [name]
    assert result["rank"] == CASES[name][2]

@pytest.mark.parametrize("field,value", [
    ("acceptedKey", 1), ("canonicalName", "Other"), ("rank", "GENUS"),
    ("kingdom", "Animalia"), ("issues", ["CONFLICT"]), ("taxonomicStatus", "ACCEPTED")
])
def test_reject_invalid_synonym(field, value):
    name = "Pennisetum alopecuroides"
    synonym, accepted, parent = evidence(name)
    synonym[field] = value
    with pytest.raises(ValueError):
        verify(name, synonym, accepted, parent)

def test_reject_wrong_accepted_rank():
    name = "Bergenia cordifolia"
    synonym, accepted, parent = evidence(name)
    accepted["rank"] = "GENUS"
    with pytest.raises(ValueError):
        verify(name, synonym, accepted, parent)

def test_reject_wrong_parent():
    name = "Waldsteinia ternata"
    synonym, accepted, parent = evidence(name)
    parent["key"] = 1
    with pytest.raises(ValueError):
        verify(name, synonym, accepted, parent)
