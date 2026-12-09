import pytest
from enrichment.image_review import validate, parse

IDENTITY={"botanical_id":"gdai-plant-000001","image_sha256":"a"*64}
VALID={**IDENTITY,"taxon_verdict":"CONSISTENT","representative":"YES","cultivar_status":"NOT_OBVIOUS","visible_features":["green leaves"],"justification":"Visible features are consistent."}

def test_valid_review():
    assert validate(VALID,IDENTITY)==VALID

@pytest.mark.parametrize("change",[
    {"botanical_id":"gdai-plant-000002"},
    {"image_sha256":"b"*64},
    {"taxon_verdict":"APPROVED"},
    {"representative":"MAYBE"},
    {"cultivar_status":"UNKNOWN"},
    {"visible_features":"leaves"},
    {"justification":""},
    {"extra":True},
])
def test_invalid_review(change):
    with pytest.raises(ValueError):
        validate({**VALID,**change},IDENTITY)

def test_incomplete_gemini():
    with pytest.raises(ValueError):
        parse("gemini",{"candidates":[{"finishReason":"MAX_TOKENS"}]})

def test_incomplete_claude():
    with pytest.raises(ValueError):
        parse("claude",{"stop_reason":"max_tokens"})
