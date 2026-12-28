from enrichment.normalize_sources import normalize_sources


def test_normalization_preserves_original():
    trait = {"value": "LISTED", "source_urls": ["https://example.org/", "https://example.org/plant"],
             "notes": "Original", "evidence_status": "RETRIEVED"}
    payload = {"profiles": [{"scientific_name": "Test", "traits": {"french_nursery_availability": trait}}]}
    result, changes = normalize_sources(payload)
    normalized = result["profiles"][0]["traits"]["french_nursery_availability"]
    assert normalized["source_urls"] == ["https://example.org/plant"]
    assert normalized["value"] is None
    assert normalized["evidence_status"] == "UNKNOWN"
    assert trait["value"] == "LISTED"
    assert len(trait["source_urls"]) == 2
    assert changes[0]["removed_urls"] == ["https://example.org/"]
    assert normalize_sources(result) == (result, [])


def test_horticultural_value_is_preserved():
    payload = {"profiles": [{"scientific_name": "Test", "traits": {
        "hardiness_min_c": {"value": -15, "source_urls": ["https://example.org/"],
                            "notes": "Original", "evidence_status": "RETRIEVED"}}}]}
    result, changes = normalize_sources(payload)
    assert result["profiles"][0]["traits"]["hardiness_min_c"]["value"] == -15
    assert len(changes) == 1


def test_malformed_url_type_not_repaired():
    payload = {"profiles": [{"scientific_name": "Test", "traits": {
        "water_need": {"source_urls": [123]}}}]}
    assert normalize_sources(payload) == (payload, [])
