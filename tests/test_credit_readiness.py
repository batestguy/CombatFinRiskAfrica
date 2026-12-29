"""Tests for Stage 5 credit data readiness gates."""

from src.models.credit.readiness import (
    SUPERLENDER_JULY_2017,
    CreditCohortSummary,
    evaluate_credit_readiness,
)


def test_superlender_july_2017_stays_on_hold():
    report = evaluate_credit_readiness(SUPERLENDER_JULY_2017)
    assert report["status"] == "HOLD"
    assert report["training_permitted"] is False
    assert report["loss_estimation_permitted"] is False
    assert report["total_applications"] == 4368
    assert report["total_due"] == 335
    assert report["mature_terms"] == 1
    assert report["total_terms"] == 4
    assert "multi_term_maturity" in report["failed_gates"]
    assert "observed_outcome_timestamps" in report["failed_gates"]
    assert "timezone_and_application_times" in report["failed_gates"]
    assert "sequential_mature_periods" in report["failed_gates"]
    assert "default_definition_and_loss_fields" in report["failed_gates"]
    assert "authorization_and_geography" in report["failed_gates"]
    assert "leakage_masking_verified" not in report["failed_gates"]


def test_well_formed_cohort_passes_all_gates():
    ready = CreditCohortSummary(
        name="Synthetic multi-term cohort",
        geography="Nigeria",
        geography_verified=True,
        authorized_access=True,
        application_count=12000,
        has_explicit_timezone=True,
        has_observed_outcome_timestamps=True,
        outcome_is_default_not_lateness=True,
        has_ead_lgd_recovery=True,
        post_application_masking_verified=True,
        sequential_mature_periods=4,
        term_coverage={
            30: {"loans": 6000, "due": 5800},
            60: {"loans": 4000, "due": 3600},
            90: {"loans": 2000, "due": 1500},
        },
    )
    report = evaluate_credit_readiness(ready)
    assert report["status"] == "READY_FOR_BASELINE"
    assert report["training_permitted"] is True
    assert report["loss_estimation_permitted"] is True
    assert report["failed_gates"] == []


def test_missing_ead_lgd_blocks_loss_estimation_only():
    no_loss = CreditCohortSummary(
        name="Default-only cohort",
        geography="Nigeria",
        geography_verified=True,
        authorized_access=True,
        application_count=5000,
        has_explicit_timezone=True,
        has_observed_outcome_timestamps=True,
        outcome_is_default_not_lateness=True,
        has_ead_lgd_recovery=False,
        post_application_masking_verified=True,
        sequential_mature_periods=3,
        term_coverage={30: {"loans": 5000, "due": 4500}},
    )
    report = evaluate_credit_readiness(no_loss)
    assert report["status"] == "READY_FOR_BASELINE"
    assert report["loss_estimation_permitted"] is False
