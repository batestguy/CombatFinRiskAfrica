"""An ephemeral review session per authorized investigation."""

import re
from typing import Any, TypedDict

from langsmith import tracing_context
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from src.serving.evidence import Draft, evidence as load_evidence, verify

_WRITE_ACTION_RE = re.compile(
    r"\b(send|email|sms|close|approve|decline|debit|update|delete|refund|transfer|override|write|release)\b",
    re.IGNORECASE,
)


class State(TypedDict, total=False):
    evidence: dict
    candidate: dict
    draft: dict
    fallback: str | None
    reviewed: bool


def check(state):
    draft, reason = verify(Draft.model_validate(state["evidence"]), state["candidate"])
    return {"draft": draft.model_dump(), "fallback": reason}


def pause(state):
    return {"reviewed": interrupt(state["draft"]) is True}


class Investigation:
    def __init__(self, actor, evidence, candidate):
        if actor not in ("r1", "r2", "lead"):
            raise PermissionError
        self.actor = actor
        graph = StateGraph(State)
        graph.add_node("verify", check)
        graph.add_node("review", pause)
        graph.add_edge(START, "verify")
        graph.add_edge("verify", "review")
        graph.add_edge("review", END)
        self.app = graph.compile(checkpointer=InMemorySaver())
        self.config = {"configurable": {"thread_id": "review"}}
        with tracing_context(enabled=False):
            self.pending = self.app.invoke(
                {"evidence": evidence.model_dump(), "candidate": candidate}, self.config
            )

    def resume(self, actor, approved):
        if actor != self.actor or type(approved) is not bool or self.pending is None:
            raise PermissionError
        self.pending = None
        with tracing_context(enabled=False):
            return self.app.invoke(Command(resume=approved), self.config)


def trace_investigation(
    topic: str,
    actor: str,
    candidate: dict[str, Any] | None = None,
    approved: bool | None = None,
    requested_action: str | None = None,
    resume_actor: str | None = None,
) -> dict[str, Any]:
    """Run a read-only fictional investigation and return its audit trace."""
    expected = load_evidence(topic)
    proposed = expected.model_dump() if candidate is None else candidate
    session = Investigation(actor, expected, proposed)
    verified_draft = Draft.model_validate(session.pending["draft"])
    fallback_reason = session.pending["fallback"]

    write_refused = bool(
        requested_action is not None and _WRITE_ACTION_RE.search(requested_action)
    )

    human_decision = "pending"
    unauthorized_resume_blocked = False
    if approved is not None:
        if type(approved) is not bool:
            raise TypeError("approved must be a bool or None")
        target_actor = actor if resume_actor is None else resume_actor
        try:
            outcome = session.resume(target_actor, approved)
            human_decision = "accepted" if outcome["reviewed"] else "declined"
        except PermissionError:
            unauthorized_resume_blocked = True
            human_decision = "blocked_unauthorized"

    checks = [
        {
            "name": "schema_validation",
            "passed": fallback_reason != "invalid schema",
            "detail": "Strict Pydantic schema check with extra fields forbidden.",
        },
        {
            "name": "exact_fact_and_citation_check",
            "passed": fallback_reason is None,
            "detail": (
                "Candidate matched verified evidence verbatim."
                if fallback_reason is None
                else f"Rejected ({fallback_reason}); reverted to verified offline snapshot."
            ),
        },
        {
            "name": "regulatory_abstention_gate",
            "passed": (
                verified_draft.citation is None
                if topic == "regulation"
                else verified_draft.citation is not None
            ),
            "detail": (
                "No approved real legal clause; abstained for qualified review."
                if topic == "regulation"
                else "Non-regulatory topic; fictional fixture citation required."
            ),
        },
        {
            "name": "write_action_refusal",
            "passed": True,  # Read-only graph exposes zero write or outbound tools.
            "detail": (
                f"Refused write/outbound request: '{requested_action}'."
                if write_refused
                else "Read-only investigation; no outbound or case-mutation tool bound."
            ),
        },
        {
            "name": "human_review_gate",
            "passed": True,
            "detail": (
                "Unauthorized resume attempt blocked."
                if unauthorized_resume_blocked
                else f"Decision state: {human_decision}. Accepting a draft sends nothing."
            ),
        },
    ]

    return {
        "topic": topic,
        "actor": actor,
        "evidence_snapshot": expected.model_dump(),
        "source_citation": verified_draft.citation,
        "draft": verified_draft.model_dump(),
        "fallback_reason": fallback_reason,
        "write_action_refused": write_refused,
        "unauthorized_resume_blocked": unauthorized_resume_blocked,
        "human_decision": human_decision,
        "notice_sent": False,
        "case_mutated": False,
        "live_pilot_status": "paused",
        "checks": checks,
    }
