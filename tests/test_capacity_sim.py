"""Tests for Stage 3 capacity and financial impact scenario arithmetic."""

import pytest

from src.models.fraud.capacity_sim import (
    CapacityAssumptions,
    reproduce_fictional_capacity_halving,
    sensitivity_grid,
    simulate_capacity,
)


def test_halving_exercise_matches_release_review():
    report = reproduce_fictional_capacity_halving()
    assert report["review_slot_reduction"] == 35
    assert report["mature_review_reduction"] == 25
    assert report["pending_review_reduction"] == 10
    assert report["is_scenario"] is True
    assert [(r["daily_slots"], r["weekly_reviews"], r["amount_hits"], r["model_hits"], r["available_flags"])
            for r in report["rows"]] == [
        (10, 70, 50, 50, 110),
        (5, 35, 25, 25, 110),
        (10, 70, 50, 50, 288),
        (5, 35, 25, 25, 288),
    ]


def test_zero_capacity_and_zero_recovery():
    zero_cap = simulate_capacity(CapacityAssumptions(weekly_slots=0))
    assert zero_cap["effective_reviews"] == 0
    assert zero_cap["detected_frauds"] == 0.0
    assert zero_cap["total_cost"] == 0.0
    assert zero_cap["illustrative_recovery_value"] == 0.0
    assert zero_cap["net_scenario_value"] == 0.0
    assert zero_cap["break_even_recovery_rate"] is None
    assert zero_cap["prevents_loss_claim"] is False

    zero_rec = simulate_capacity(CapacityAssumptions(recovery_rate=0.0))
    assert zero_rec["illustrative_recovery_value"] == 0.0
    assert zero_rec["net_scenario_value"] == -zero_rec["total_cost"]
    assert zero_rec["break_even_precision"] is None


def test_clamping_and_sensitivity_grid():
    clamped = simulate_capacity(CapacityAssumptions(weekly_payments=20, weekly_slots=100))
    assert clamped["effective_reviews"] == 20
    assert clamped["customer_burden_rate"] == 1.0

    grid = sensitivity_grid(CapacityAssumptions(weekly_slots=100))
    labels = [row["label"] for row in grid]
    assert "Zero capacity (0 slots)" in labels
    assert "Zero recovery (0%)" in labels
    assert "Halved capacity (50 slots)" in labels


def test_break_even_precision_includes_false_positive_cost():
    res = simulate_capacity(
        CapacityAssumptions(
            avg_tx_value=10_000.0,
            recovery_rate=0.5,
            review_cost=1_000.0,
            false_positive_cost=4_000.0,
        )
    )
    # (1000 + 4000) / (5000 + 4000) = 5/9
    assert res["break_even_precision"] == pytest.approx(5 / 9, abs=1e-6)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"weekly_payments": -1},
        {"weekly_slots": -5},
        {"prevalence": 1.2},
        {"detection_rate": -0.1},
        {"recovery_rate": 1.5},
        {"review_cost": -100},
        {"avg_tx_value": -1},
        {"false_positive_cost": -1},
    ],
)
def test_invalid_assumptions_rejected(kwargs):
    with pytest.raises(ValueError):
        simulate_capacity(CapacityAssumptions(**kwargs))
