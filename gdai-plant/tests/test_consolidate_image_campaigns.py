import pytest
from enrichment.consolidate_image_campaigns import consolidate, priority

def row(taxon="CONSISTENT", representative="YES", cultivar="NOT_OBVIOUS"):
    review = dict(taxon_verdict=taxon, representative=representative, cultivar_status=cultivar)
    return dict(botanical_id="gdai-plant-000001", scientific_name="Acer campestre",
                status="REVIEW_REQUIRED", gemini=review.copy(), claude=review.copy())

@pytest.mark.parametrize("values,expected", [
    (("CONSISTENT", "YES", "NOT_OBVIOUS"), 0),
    (("CONSISTENT", "YES", "UNCERTAIN"), 1),
    (("CONSISTENT", "YES", "SPECIFIC"), 2),
    (("UNCERTAIN", "YES", "NOT_OBVIOUS"), 2),
    (("CONSISTENT", "NO", "NOT_OBVIOUS"), 2),
    (("INCONSISTENT", "YES", "NOT_OBVIOUS"), 3),
])
def test_priority(values, expected):
    assert priority(row(*values)) == expected

def test_missing():
    assert priority(dict(status="MISSING_REVIEW")) == 4

def run(*rows):
    return consolidate([{"plants": r} for r in rows], [row()])

def test_improvement_and_tie():
    result = run([row(cultivar="SPECIFIC")], [row()], [row()])
    plant = result["plants"][0]
    assert plant["selected"]["version"] == "V2"
    assert plant["priority"] == "P0"
    assert len(plant["history"]) == 3
    assert plant["publication_approved"] is False
    assert result["summary"]["publication_approved"] == 0

def test_missing_does_not_replace():
    result = run([row(cultivar="UNCERTAIN")], [dict(row(), status="MISSING_REVIEW")])
    assert result["plants"][0]["selected"]["version"] == "V1"

@pytest.mark.parametrize("baseline", [[], [row(), row()], [dict(row(), scientific_name="Other")]])
def test_invalid_baseline(baseline):
    with pytest.raises(ValueError):
        run(baseline)
