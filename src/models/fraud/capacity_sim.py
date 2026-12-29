"""Closed-form capacity and financial impact scenario arithmetic (Stage 3).

Every financial output is a hypothetical scenario under user-editable
assumptions. No prevented losses, real recoveries, or operational savings
are claimed.
"""

from dataclasses import dataclass, replace
from typing import Any


@dataclass(frozen=True)
class CapacityAssumptions:
    currency: str = "UGX"
    period: str = "weekly"
    weekly_payments: int = 672
    weekly_slots: int = 70
    prevalence: float = 0.05
    avg_tx_value: float = 80_000.0
    review_cost: float = 2_500.0
    detection_rate: float = 0.80
    recovery_rate: float = 0.50
    false_positive_cost: float = 0.0

    def validate(self) -> None:
        if isinstance(self.weekly_payments, bool) or self.weekly_payments < 0:
            raise ValueError("weekly_payments must be a non-negative integer")
        if isinstance(self.weekly_slots, bool) or self.weekly_slots < 0:
            raise ValueError("weekly_slots must be a non-negative integer")
        if not 0.0 <= self.prevalence <= 1.0:
            raise ValueError("prevalence must be between 0 and 1")
        if self.avg_tx_value < 0:
            raise ValueError("avg_tx_value must be non-negative")
        if self.review_cost < 0:
            raise ValueError("review_cost must be non-negative")
        if not 0.0 <= self.detection_rate <= 1.0:
            raise ValueError("detection_rate must be between 0 and 1")
        if not 0.0 <= self.recovery_rate <= 1.0:
            raise ValueError("recovery_rate must be between 0 and 1")
        if self.false_positive_cost < 0:
            raise ValueError("false_positive_cost must be non-negative")


def simulate_capacity(assumptions: CapacityAssumptions) -> dict[str, Any]:
    """Compute hypothetical weekly costs, customer burden, and break-even checks."""
    assumptions.validate()
    effective_reviews = min(assumptions.weekly_slots, assumptions.weekly_payments)
    expected_frauds = assumptions.weekly_payments * assumptions.prevalence
    detected_frauds = (
        0.0
        if effective_reviews == 0
        else min(float(effective_reviews), expected_frauds * assumptions.detection_rate)
    )
    false_positives = max(0.0, effective_reviews - detected_frauds)
    missed_frauds = max(0.0, expected_frauds - detected_frauds)

    review_cost_total = effective_reviews * assumptions.review_cost
    fp_cost_total = false_positives * assumptions.false_positive_cost
    total_cost = review_cost_total + fp_cost_total
    illustrative_recovery_value = (
        detected_frauds * assumptions.avg_tx_value * assumptions.recovery_rate
    )
    net_scenario_value = illustrative_recovery_value - total_cost
    customer_burden_rate = (
        effective_reviews / assumptions.weekly_payments
        if assumptions.weekly_payments > 0
        else 0.0
    )
    precision = detected_frauds / effective_reviews if effective_reviews > 0 else None

    gross_detected_value = detected_frauds * assumptions.avg_tx_value
    break_even_recovery_rate = (
        total_cost / gross_detected_value if gross_detected_value > 0 else None
    )
    precision_denominator = (
        assumptions.avg_tx_value * assumptions.recovery_rate
        + assumptions.false_positive_cost
    )
    break_even_precision = (
        (assumptions.review_cost + assumptions.false_positive_cost) / precision_denominator
        if precision_denominator > 0
        else None
    )

    return {
        "currency": assumptions.currency,
        "period": assumptions.period,
        "is_scenario": True,
        "prevents_loss_claim": False,
        "weekly_payments": assumptions.weekly_payments,
        "weekly_slots": assumptions.weekly_slots,
        "effective_reviews": effective_reviews,
        "expected_frauds": round(expected_frauds, 4),
        "detected_frauds": round(detected_frauds, 4),
        "false_positives": round(false_positives, 4),
        "missed_frauds": round(missed_frauds, 4),
        "precision": round(precision, 6) if precision is not None else None,
        "customer_burden_rate": round(customer_burden_rate, 6),
        "review_cost_total": round(review_cost_total, 2),
        "fp_cost_total": round(fp_cost_total, 2),
        "total_cost": round(total_cost, 2),
        "illustrative_recovery_value": round(illustrative_recovery_value, 2),
        "net_scenario_value": round(net_scenario_value, 2),
        "break_even_recovery_rate": (
            round(break_even_recovery_rate, 6)
            if break_even_recovery_rate is not None
            else None
        ),
        "break_even_precision": (
            round(break_even_precision, 6) if break_even_precision is not None else None
        ),
    }


def reproduce_fictional_capacity_halving() -> dict[str, Any]:
    """Reproduce the 70 -> 35 weekly review exercise from docs/release_review.md."""
    weeks = [
        {"period": "2019-01-09 to 2019-01-15 UTC", "available_flags": 110},
        {"period": "2019-01-16 to 2019-01-22 UTC", "available_flags": 288},
    ]
    rows = []
    for week in weeks:
        for daily_slots in (10, 5):
            weekly_reviews = 7 * daily_slots
            mature_reviews = 5 * daily_slots
            pending_reviews = weekly_reviews - mature_reviews
            rows.append(
                {
                    "period": week["period"],
                    "daily_slots": daily_slots,
                    "weekly_reviews": weekly_reviews,
                    "mature_reviews": mature_reviews,
                    "pending_reviews": pending_reviews,
                    "amount_hits": mature_reviews,
                    "model_hits": mature_reviews,
                    "available_flags": week["available_flags"],
                }
            )
    return {
        "source": "docs/release_review.md & scripts/compare_demo_capacity.py",
        "is_scenario": True,
        "review_slot_reduction": 35,
        "mature_review_reduction": 25,
        "pending_review_reduction": 10,
        "note": (
            "Halving 70 weekly slots to 35 removes 35 reviews per week "
            "(25 with available outcomes and 10 still pending after a simulated 48-hour wait). "
            "Fewer reviews are distinct from confirmed fraud losses."
        ),
        "rows": rows,
    }


def sensitivity_grid(base: CapacityAssumptions) -> list[dict[str, Any]]:
    """Run key boundary and sensitivity checks around the baseline assumptions."""
    base.validate()
    cases = [
        ("Baseline capacity", base),
        (
            f"Halved capacity ({base.weekly_slots // 2} slots)",
            replace(base, weekly_slots=base.weekly_slots // 2),
        ),
        ("Zero capacity (0 slots)", replace(base, weekly_slots=0)),
        ("Zero recovery (0%)", replace(base, recovery_rate=0.0)),
        ("Half prevalence", replace(base, prevalence=base.prevalence / 2)),
        ("Double prevalence", replace(base, prevalence=min(1.0, base.prevalence * 2))),
        ("High recovery (80%)", replace(base, recovery_rate=0.80)),
    ]
    results = []
    for label, assumptions in cases:
        outcome = simulate_capacity(assumptions)
        outcome["label"] = label
        results.append(outcome)
    return results
