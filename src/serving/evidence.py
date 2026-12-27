"""Offline evidence. No provider import, credentials, unrestricted prompt or action."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

Topic = Literal["credit", "fraud", "portfolio", "stress", "monitoring", "regulation"]


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    topic: Topic
    fact: str
    citation: str | None


def history(cutoff, repayments):
    return tuple(day for day in repayments if day <= cutoff)


def evidence(topic):
    days = (date(2020, 7, 8), date(2020, 7, 12))
    (known,) = history(date(2020, 7, 10), days)
    budget = 70
    available, total = 480, 672
    facts = {
        "credit": (
            f"At application on 10 July, only the {known.day} July repayment was known. "
            "Exclude 12 July. No credit score is available.",
            "credit",
        ),
        "fraud": (
            "At 10:00 UTC, UGX 60,000 and three prior payments contributed 40 points each. "
            "SCORE_LIMIT triggered review by 10:30 UTC.",
            "payment",
        ),
        "portfolio": (
            f"Halving {budget} weekly slots to {budget // 2} removes {budget // 2} reviews per week.",
            "capacity",
        ),
        "stress": (
            "Hypothetical severe scenario: GDP growth falls from 3% to -2% "
            "and the nonperforming loan ratio rises from 5% to 10%.",
            "stress",
        ),
        "monitoring": (
            f"16–22 January 2019 UTC: {available} of {total} outcomes available, "
            f"{total - available} pending. Doubled amounts triggered an input alert.",
            "monitor",
        ),
        "regulation": (
            "No approved applicable clause. Refer for qualified review.",
            None,
        ),
    }
    fact, source = facts[topic]
    return Draft(
        topic=topic, fact=fact, citation=f"demo/{source}/v1" if source else None
    )


def verify(expected, payload):
    try:
        draft = Draft.model_validate(payload)
    except ValueError:
        return expected, "invalid schema"
    if draft != expected:
        return expected, "unsupported draft"
    return draft, None


def case_brief(replay):
    if not replay["matches"]:
        return {"status": "abstained"}
    decision = replay["replay"]
    return {
        "status": "human review required",
        "source": "authorized case replay",
        "brief": {k: decision[k] for k in ("score", "reasons", "hits", "prior_count")},
        "notice": "Your payment was flagged for review. A reviewer will check the recorded activity.",
    }
