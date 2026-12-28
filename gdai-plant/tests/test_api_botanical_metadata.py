from pathlib import Path
import pytest
from api.botanical_metadata import BotanicalMetadata

ROOT = Path(__file__).resolve().parents[1]
MODEL = "rf-fr-idf-v1"
RESULT = {"plant_id":1,"scientific_name":"Acer campestre","score":0.91,
          "method":"RANDOM_FOREST","reasons":[]}

def test_release_loads():
    metadata = BotanicalMetadata(ROOT/"data/metadata/v1")
    assert len(metadata.entries)==78

def test_enrichment_preserves_prediction():
    metadata = BotanicalMetadata(ROOT/"data/metadata/v1")
    result = metadata.enrich(MODEL,[RESULT])[0]
    assert all(result[k]==v for k,v in RESULT.items())
    assert result["botanical_id"]=="gdai-plant-000001"
    assert result["common_names"]["fr"] and result["common_names"]["en"]
    assert result["image"]["attribution"]
    assert "botanical_id" not in RESULT

def test_unknown_model_unchanged():
    metadata = BotanicalMetadata(ROOT/"data/metadata/v1")
    assert metadata.enrich("other",[RESULT])==[RESULT]

def test_name_mismatch_unchanged():
    metadata = BotanicalMetadata(ROOT/"data/metadata/v1")
    item = dict(RESULT,scientific_name="Other species")
    assert metadata.enrich(MODEL,[item])==[item]

def test_disabled_enrichment():
    assert BotanicalMetadata().enrich(MODEL,[RESULT])==[RESULT]

def test_preserves_order_and_count():
    metadata = BotanicalMetadata(ROOT/"data/metadata/v1")
    results = [{"plant_id":key[1],"scientific_name":p["scientific_name"],
                "score":0.8,"method":"RANDOM_FOREST","reasons":[]}
               for key,p in list(metadata.entries.items())[:5]][::-1]
    enriched = metadata.enrich(MODEL,results)
    assert len(enriched)==len(results)
    assert [r["plant_id"] for r in enriched]==[r["plant_id"] for r in results]
    assert all(r["image"] for r in enriched)

def test_missing_configured_release_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        BotanicalMetadata(tmp_path)
