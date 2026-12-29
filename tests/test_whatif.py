"""Tests for Stage 2 pure what-if payment explanations."""

import pytest

from src.serving.whatif import compare_to_original, simulate_whatif


def test_fr1048_stays_review_at_81_via_velocity():
    original = simulate_whatif(amount=125000, prior_count=5, threshold=80)
    assert original["point_contributions"] == {
        "amount_points": 40,
        "activity_points": 40,
        "total_points": 80,
        "is_probability": False,
    }
    assert original["independent_triggers"] == ["SCORE_LIMIT", "VELOCITY"]
    assert original["action"] == "REVIEW"

    raised = simulate_whatif(amount=125000, prior_count=5, threshold=81)
    assert raised["point_contributions"]["total_points"] == 80
    assert raised["independent_triggers"] == ["VELOCITY"]
    assert raised["action"] == "REVIEW"

    diff = compare_to_original(original, raised)
    assert not diff["action_changed"]
    assert diff["triggers_removed"] == ["SCORE_LIMIT"]
    assert diff["triggers_kept"] == ["VELOCITY"]
    assert diff["original_untouched"] is True


def test_fr1050_counterexample_clears_at_81():
    original = simulate_whatif(amount=82000, prior_count=3, threshold=80)
    assert original["independent_triggers"] == ["SCORE_LIMIT"]
    assert original["action"] == "REVIEW"

    raised = simulate_whatif(amount=82000, prior_count=3, threshold=81)
    assert raised["independent_triggers"] == []
    assert raised["action"] == "NO_REVIEW"
    assert "not" not in raised["explanation"].lower() or "no review rule" in raised["explanation"].lower()

    diff = compare_to_original(original, raised)
    assert diff["action_changed"] is True
    assert diff["original_action"] == "REVIEW"
    assert diff["copy_action"] == "NO_REVIEW"


def test_boundaries_negative_list_and_unavailable():
    below = simulate_whatif(amount=49999, prior_count=3, threshold=80)
    assert below["point_contributions"]["amount_points"] == 0
    assert below["point_contributions"]["activity_points"] == 40
    assert below["action"] == "NO_REVIEW"

    negative_exact = simulate_whatif(amount=-50000, prior_count=3, threshold=80)
    assert negative_exact["point_contributions"]["total_points"] == 80
    assert negative_exact["action"] == "REVIEW"

    listed_only = simulate_whatif(amount=100, prior_count=0, threshold=80, listed=True)
    assert listed_only["point_contributions"]["total_points"] == 0
    assert listed_only["independent_triggers"] == ["LIST_MATCH"]
    assert listed_only["action"] == "REVIEW"

    offline = simulate_whatif(amount=125000, prior_count=5, threshold=80, scorer_available=False)
    assert offline["point_contributions"]["total_points"] is None
    assert offline["independent_triggers"] == ["SCORER_UNAVAILABLE"]
    assert offline["action"] == "REVIEW"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"amount": True, "prior_count": 0},
        {"amount": 100, "prior_count": -1},
        {"amount": 100, "prior_count": 501},
        {"amount": 100, "prior_count": 0, "threshold": 201},
        {"amount": 100, "prior_count": 0, "threshold": -1},
    ],
)
def test_invalid_inputs_rejected(kwargs):
    with pytest.raises(ValueError):
        simulate_whatif(**kwargs)
