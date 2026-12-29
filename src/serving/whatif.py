"""Pure what-if evaluation helper for Stage 2 payment review explanations.

All calculations delegate to ``src.serving.review.evaluate`` on a copied
payment so the original decision, queue state, and evidence remain immutable.
Rule points are never probabilities.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

from .review import Payment, evaluate, points, unavailable

BASE_START = datetime(2026, 1, 14, 10, 0, tzinfo=UTC)
MAX_PRIOR_EVENTS = 500


def _validate_inputs(amount: int, prior_count: int, threshold: int) -> None:
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValueError("amount must be an integer in UGX")
    if abs(amount) >= 10**15:
        raise ValueError("amount exceeds supported UGX range")
    if isinstance(prior_count, bool) or not isinstance(prior_count, int):
        raise ValueError("prior_count must be an integer")
    if not 0 <= prior_count <= MAX_PRIOR_EVENTS:
        raise ValueError(f"prior_count must be between 0 and {MAX_PRIOR_EVENTS}")
    if isinstance(threshold, bool) or not isinstance(threshold, int):
        raise ValueError("threshold must be an integer")
    if not 0 <= threshold <= 200:
        raise ValueError("threshold must be between 0 and 200")


def _build_copy(amount: int, prior_count: int, listed: bool) -> Payment:
    # Evenly spaced strictly earlier starts within [start - 1h, start).
    history = [
        (
            BASE_START - timedelta(minutes=min(59, max(1, (i + 1) * 55 // max(prior_count, 1))))
            if prior_count <= 55
            else BASE_START - timedelta(seconds=max(1, (i + 1) * 3500 // prior_count))
        ).isoformat()
        for i in range(prior_count)
    ]
    return Payment(
        synthetic=True,
        payment_id="WHATIF-COPY",
        customer="WHATIF-CUST",
        currency="UGX",
        amount=amount,
        start=BASE_START.isoformat(),
        history=history,
        listed=bool(listed),
    )


def simulate_whatif(
    amount: int,
    prior_count: int,
    threshold: int = 80,
    listed: bool = False,
    scorer_available: bool = True,
) -> dict[str, Any]:
    """Evaluate a copied fictional payment without mutating any case state."""
    _validate_inputs(amount, prior_count, threshold)
    payment = _build_copy(amount, prior_count, listed)
    scorer = points if scorer_available else unavailable
    outcome = evaluate(payment, scorer=scorer, threshold=threshold)
    reasons = outcome["reasons"]
    amount_points = 40 if "AMOUNT" in reasons else 0
    activity_points = 40 if "ACTIVITY" in reasons else 0
    return {
        "amount": amount,
        "prior_count": prior_count,
        "threshold": threshold,
        "listed": bool(listed),
        "scorer_available": bool(scorer_available),
        "point_contributions": {
            "amount_points": amount_points if scorer_available else None,
            "activity_points": activity_points if scorer_available else None,
            "total_points": outcome["score"],
            "is_probability": False,
        },
        "independent_triggers": list(outcome["hits"]),
        "score_trigger_met": "SCORE_LIMIT" in outcome["hits"],
        "velocity_trigger_met": "VELOCITY" in outcome["hits"],
        "list_trigger_met": "LIST_MATCH" in outcome["hits"],
        "scorer_unavailable": "SCORER_UNAVAILABLE" in outcome["hits"],
        "action": outcome["action"],
        "explanation": explain_outcome(outcome),
    }


def explain_outcome(outcome: dict[str, Any]) -> str:
    """Return a concise plain-language explanation of the rule outcome."""
    hits = outcome["hits"]
    if "SCORER_UNAVAILABLE" in hits:
        extra = (
            " (fictional demo list match also fired)"
            if "LIST_MATCH" in hits
            else ""
        )
        return f"Scoring is unavailable, so the payment routes to manual review{extra}."
    if not hits:
        return (
            f"No review rule fired ({outcome['score']} pts is below threshold "
            f"{outcome['threshold']}, with fewer than 5 prior payments and no list match)."
        )
    parts: list[str] = []
    if "SCORE_LIMIT" in hits:
        parts.append(
            f"rule points ({outcome['score']}) met threshold {outcome['threshold']}"
        )
    if "VELOCITY" in hits:
        parts.append(
            f"{outcome['prior_count']} prior payments triggered the independent frequency rule (5+)"
        )
    if "LIST_MATCH" in hits:
        parts.append("the fictional demo list rule triggered independently")
    return "Routed to review because " + "; ".join(parts) + "."


def compare_to_original(
    original: dict[str, Any],
    copy: dict[str, Any],
) -> dict[str, Any]:
    """Compare a copied what-if result against an original simulation result."""
    orig_hits = set(original["independent_triggers"])
    copy_hits = set(copy["independent_triggers"])
    return {
        "action_changed": original["action"] != copy["action"],
        "original_action": original["action"],
        "copy_action": copy["action"],
        "original_score": original["point_contributions"]["total_points"],
        "copy_score": copy["point_contributions"]["total_points"],
        "triggers_added": sorted(copy_hits - orig_hits),
        "triggers_removed": sorted(orig_hits - copy_hits),
        "triggers_kept": sorted(orig_hits & copy_hits),
        "original_untouched": True,
    }
