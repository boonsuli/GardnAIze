import json
from enrichment.api_usage_report import audit


def test_usage_audit(tmp_path):
    for name, request, usage in [
        ("gemini-run-v1", {"model": "g"}, {"promptTokenCount": 10}),
        ("gemini-run-v2", {"model": "g"}, {"promptTokenCount": 20}),
        ("gemini-run-v3", None, {"promptTokenCount": 20}),
        ("claude-run-v1", {"model": "c"}, None),
    ]:
        run = tmp_path / "batch-01" / name
        run.mkdir(parents=True)
        if request is not None:
            (run / "request.json").write_text(json.dumps(request))
        if usage is not None:
            (run / "usage.json").write_text(json.dumps(usage))
    report = audit(tmp_path)
    assert report["api_calls"] == 0
    assert report["totals"]["gemini/g"]["recorded_attempts"] == 2
    assert report["totals"]["gemini/g"]["counters"]["promptTokenCount"] == 30
    assert report["totals"]["claude/c"]["unknown_usage"] == 1
    assert report["billing_status"] == "NOT_RECONCILED"


def test_empty_audit(tmp_path):
    assert audit(tmp_path)["totals"] == {}
