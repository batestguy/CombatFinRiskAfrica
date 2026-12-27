"""An ephemeral review session per authorized investigation."""

from typing import TypedDict

from langsmith import tracing_context
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from src.serving.evidence import Draft, verify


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
