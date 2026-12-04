"""Offline unit economics in one explicitly selected currency."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def calculate(config):
    currency = config["currency"]
    if currency not in ("EUR", "USD"):
        raise ValueError("Use a single currency: EUR or USD")
    volume = config["forecast_analyses"]
    if type(volume) is not int or volume <= 0:
        raise ValueError("forecast_analyses must be a positive integer")

    def amounts(section):
        result = {}
        for key, value in config[section].items():
            if value is None:
                result[key] = None
                continue
            number = Decimal(str(value))
            if not number.is_finite() or number < 0:
                raise ValueError(f"Invalid cost: {section}/{key}")
            result[key] = number
        return result

    dataset = amounts("dataset_costs")
    fixed = amounts("period_fixed_costs")
    direct = amounts("per_analysis_costs")
    missing = [f"{section}/{key}" for section, values in
               (("dataset_costs", dataset), ("period_fixed_costs", fixed),
                ("per_analysis_costs", direct))
               for key, value in values.items() if value is None]
    subtotal = lambda values: sum((v for v in values.values() if v is not None), Decimal(0))
    allocation = subtotal(dataset) / volume
    fixed_allocation = subtotal(fixed) / volume
    marginal = subtotal(direct)
    return {
        "currency": currency, "forecast_analyses": volume,
        "status": "PARTIAL_ESTIMATE" if missing else "SCENARIO_ESTIMATE",
        "unknown_costs": missing,
        "known_dataset_total": str(subtotal(dataset)),
        "known_dataset_cost_per_analysis": str(allocation),
        "known_fixed_cost_per_analysis": str(fixed_allocation),
        "known_direct_cost_per_analysis": str(marginal),
        "known_total_cost_per_analysis": str(allocation + fixed_allocation + marginal),
        "complete_estimate": None if missing else str(allocation + fixed_allocation + marginal),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(calculate(json.loads(args.config.read_text())), indent=2))


if __name__ == "__main__":
    main()
