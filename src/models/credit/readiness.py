"""Credit data readiness gate audit (Stage 5).

Evaluates whether a lending dataset satisfies the seven mandatory prerequisites
for credible forward validation before any credit model is fitted.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CreditCohortSummary:
    name: str
    geography: str
    geography_verified: bool
    authorized_access: bool
    application_count: int
    has_explicit_timezone: bool
    has_observed_outcome_timestamps: bool
    outcome_is_default_not_lateness: bool
    has_ead_lgd_recovery: bool
    post_application_masking_verified: bool
    sequential_mature_periods: int
    term_coverage: dict[int, dict[str, int]]
    history_rows: int = 0
    masked_closure_timestamps: int = 0
    masked_first_payment_timestamps: int = 0
    applicants_without_history: int = 0


# Exact aggregate counts from reports/split_feasibility.md (SuperLender July 2017).
SUPERLENDER_JULY_2017 = CreditCohortSummary(
    name="SuperLender repeat loans (July 2017)",
    geography="Nigeria (inferred)",
    geography_verified=False,
    authorized_access=True,
    application_count=4368,
    has_explicit_timezone=False,
    has_observed_outcome_timestamps=False,
    outcome_is_default_not_lateness=False,
    has_ead_lgd_recovery=False,
    post_application_masking_verified=True,
    sequential_mature_periods=0,
    term_coverage={
        15: {"loans": 919, "due": 335, "late_due": 125, "on_time_due": 210},
        30: {"loans": 3129, "due": 0, "late_due": 0, "on_time_due": 0},
        60: {"loans": 288, "due": 0, "late_due": 0, "on_time_due": 0},
        90: {"loans": 32, "due": 0, "late_due": 0, "on_time_due": 0},
    },
    history_rows=18183,
    masked_closure_timestamps=756,
    masked_first_payment_timestamps=664,
    applicants_without_history=9,
)


def evaluate_credit_readiness(cohort: CreditCohortSummary) -> dict[str, Any]:
    """Check all seven Stage 5 gates and return READY or HOLD with failed gates."""
    total_terms = len(cohort.term_coverage)
    mature_terms = sum(
        1 for stats in cohort.term_coverage.values() if stats.get("due", 0) > 0
    )
    total_due = sum(stats.get("due", 0) for stats in cohort.term_coverage.values())

    gates = [
        {
            "id": "timezone_and_application_times",
            "label": "Explicit timezone and application timestamps",
            "passed": cohort.has_explicit_timezone and cohort.application_count > 0,
            "detail": (
                "Application timestamps carry an explicit timezone."
                if cohort.has_explicit_timezone
                else "Source clock timezone is unspecified."
            ),
        },
        {
            "id": "observed_outcome_timestamps",
            "label": "Observed outcome timestamps (not proxy due dates)",
            "passed": cohort.has_observed_outcome_timestamps,
            "detail": (
                "Actual settlement/default timestamps are recorded."
                if cohort.has_observed_outcome_timestamps
                else "Only proxy due dates (approval + term) are available."
            ),
        },
        {
            "id": "multi_term_maturity",
            "label": "Mature outcomes across all loan terms",
            "passed": total_terms > 0 and mature_terms == total_terms,
            "detail": (
                f"{mature_terms} of {total_terms} term bands have mature outcomes "
                f"({total_due:,} of {cohort.application_count:,} loans estimated due)."
            ),
        },
        {
            "id": "sequential_mature_periods",
            "label": "At least 3 sequential mature periods (train, calibrate, test)",
            "passed": cohort.sequential_mature_periods >= 3,
            "detail": (
                f"{cohort.sequential_mature_periods} sequential mature period(s) available; "
                "minimum required is 3."
            ),
        },
        {
            "id": "default_definition_and_loss_fields",
            "label": "Default distinct from repeat-loan lateness (EAD/LGD for loss)",
            "passed": cohort.outcome_is_default_not_lateness,
            "detail": (
                "Default label is distinguished from late settlement."
                if cohort.outcome_is_default_not_lateness
                else "Target measures repeat-loan lateness, not default; EAD/LGD/recovery missing."
            ),
        },
        {
            "id": "leakage_masking_verified",
            "label": "Post-application leakage masking verified",
            "passed": cohort.post_application_masking_verified,
            "detail": (
                f"Masked {cohort.masked_closure_timestamps} closure and "
                f"{cohort.masked_first_payment_timestamps} first-payment timestamps at/after application."
                if cohort.post_application_masking_verified
                else "Decision-time masking audit not yet completed."
            ),
        },
        {
            "id": "authorization_and_geography",
            "label": "Authorized access and verified geography",
            "passed": cohort.authorized_access and cohort.geography_verified,
            "detail": (
                f"Authorized={cohort.authorized_access}; geography={cohort.geography} "
                f"(verified={cohort.geography_verified})."
            ),
        },
    ]

    failed_gates = [gate["id"] for gate in gates if not gate["passed"]]
    status = "READY_FOR_BASELINE" if not failed_gates else "HOLD"
    return {
        "cohort": cohort.name,
        "status": status,
        "training_permitted": status == "READY_FOR_BASELINE",
        "loss_estimation_permitted": (
            status == "READY_FOR_BASELINE" and cohort.has_ead_lgd_recovery
        ),
        "total_applications": cohort.application_count,
        "total_due": total_due,
        "mature_terms": mature_terms,
        "total_terms": total_terms,
        "passed_count": len(gates) - len(failed_gates),
        "total_gates": len(gates),
        "failed_gates": failed_gates,
        "gates": gates,
    }
