import pytest
from enrichment.unit_economics import calculate


def config():
    return {"currency": "EUR", "forecast_analyses": 1000,
            "dataset_costs": {"gemini": 6, "claude": 4},
            "period_fixed_costs": {"aws": 20},
            "per_analysis_costs": {"vision": 0.02}}


def test_allocation():
    result = calculate(config())
    assert result["known_dataset_cost_per_analysis"] == "0.01"
    assert result["complete_estimate"] == "0.05"


def test_unknown_is_not_free():
    data = config()
    data["per_analysis_costs"]["vision"] = None
    result = calculate(data)
    assert result["complete_estimate"] is None
    assert result["status"] == "PARTIAL_ESTIMATE"


def test_invalid_volume():
    data = config()
    data["forecast_analyses"] = 0
    with pytest.raises(ValueError):
        calculate(data)
