"""CLI runner for Stage 3 hypothetical capacity and financial scenarios."""

import json

from src.models.fraud.capacity_sim import (
    CapacityAssumptions,
    reproduce_fictional_capacity_halving,
    sensitivity_grid,
    simulate_capacity,
)


def main() -> None:
    base = CapacityAssumptions()
    output = {
        "disclaimer": (
            "Hypothetical scenarios only. No prevented losses, real recoveries, "
            "or operational staffing approvals are claimed."
        ),
        "halving_reproduction": reproduce_fictional_capacity_halving(),
        "baseline_scenario": simulate_capacity(base),
        "sensitivity": sensitivity_grid(base),
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
