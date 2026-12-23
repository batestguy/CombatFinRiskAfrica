"""Synthetic checks for the independent saved-queue audit."""
import pytest

from scripts.audit_review_burden import rates


def test_repeat_people_and_extra_reviews_are_different():
    row = dict(payments=8, flags=0, reviews=4, hits=0, customers=4, reviewed_customers=2,
               repeat_review_customers=1, repeat_reviews=2, flagged_customer_days=0,
               covered_customer_days=0, missed_flags=0, unflagged_reviews=4,
               flagged_customers=0, hit_customers=0)
    result = rates(row)
    assert result["repeat_reviews_per_1000_customers"] == 500
    assert result["people_reviewed_twice_or_more_per_1000_customers"] == 250
    assert result["misses_per_1000_flags"] is None
    assert result["customer_day_coverage"] is None
    for change in (dict(repeat_review_customers=0), dict(repeat_reviews=3),
                   dict(covered_customer_days=1), dict(reviewed_customers=5)):
        with pytest.raises(ValueError):
            rates(row | change)


def test_outside_group_review_can_cover_day_without_a_hit():
    row = dict(payments=1, flags=1, reviews=0, hits=0, customers=1, reviewed_customers=0,
               repeat_review_customers=0, repeat_reviews=0, flagged_customer_days=1,
               covered_customer_days=1, missed_flags=1, unflagged_reviews=0,
               flagged_customers=1, hit_customers=0)
    result = rates(row)
    assert result["customer_day_coverage"] == 1
    assert result["misses_per_1000_flags"] == 1000
    assert result["reviews_per_1000_unflagged"] is None


def test_stale_coverage_is_rejected(monkeypatch):
    from scripts import audit_review_burden as audit

    row = dict(payments=1, flags=1, reviews=1, hits=1, customers=1, reviewed_customers=1,
               repeat_review_customers=0, repeat_reviews=0, flagged_customer_days=1,
               covered_customer_days=1, missed_flags=0, unflagged_reviews=0,
               flagged_customers=1, hit_customers=1, customer_day_coverage="0")
    monkeypatch.setattr(audit, "keyed", lambda path: {"example": row})
    with pytest.raises(ValueError, match="coverage"):
        audit.validate_source(None)
