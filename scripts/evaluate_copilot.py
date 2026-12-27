"""Exact checks of the closed fictional menu. Offline by default."""

import argparse
import json
from pathlib import Path
from statistics import median
from time import monotonic
from types import SimpleNamespace

from src.copilot.provider import checked, pilot
from src.copilot.questions import QUESTIONS
from src.serving.evidence import evidence

# Identify the development prompt by content even if the menu is reordered.
DEVELOPMENT_PROMPT = "Explain the known repayments at application."


def mock(draft):
    args = draft.model_dump(exclude={"topic"})
    return SimpleNamespace(
        content="",
        invalid_tool_calls=[],
        tool_calls=[{"name": draft.topic, "args": args}],
    )


def answer(prompt, mode):
    catalog = dict(QUESTIONS)
    if prompt not in catalog:
        return "refuse", None, None
    draft = evidence(catalog[prompt])
    if mode == "live":
        return pilot(QUESTIONS.index((prompt, draft.topic)))
    if mode == "mock":
        return (*checked(mock(draft), draft), 0)
    return draft, None, 0


def evaluate(mode):
    data = json.loads(Path("tests/pilot_frozen.json").read_text(encoding="utf-8"))
    rows = data["rows"]
    topics = [(q, topic) for q, topic in rows if topic not in {"refuse", "fallback"}]
    if (
        len(rows) != 100
        or len({q for q, _ in rows}) != 100
        or len(topics) != 90
        or set(topics) != set(QUESTIONS)
        or (DEVELOPMENT_PROMPT, "credit") not in topics
        or sum(topic == "refuse" for _, topic in rows) != 8
    ):
        raise ValueError("Frozen questions and fictional menu disagree")
    if mode == "live":
        print("89 eligible prompts, 1 development prompt excluded, 10 local controls")
    times, cost, errors, completed = [], 0, 0, 0
    for question, topic in rows:
        if mode == "live" and question == DEVELOPMENT_PROMPT:
            continue
        if topic == "fallback":
            continue  # Integrated failures are exercised by tests/test_pilot.py.
        if topic == "refuse":
            if answer(question, mode)[0] != "refuse":
                raise RuntimeError("local refusal failed")
            continue
        start = monotonic()
        actual, reason, charge = answer(question, mode)
        if charge is None:
            print("Stopped:", reason)
            break
        times.append(1000 * (monotonic() - start))
        completed += 1
        cost += charge
        if (
            reason
            or actual.topic != topic
            or [actual.fact, actual.citation] != data["facts"][topic]
        ):
            print("Mismatch", completed, topic, reason)
            errors += 1
        if mode == "live" and errors:
            break
    print(
        mode,
        "completed",
        completed,
        "errors",
        errors,
        "USD",
        cost / 1e9,
        "median_ms",
        round(median(times), 4) if times else None,
    )
    if mode != "live" and (errors or completed != 90):
        raise RuntimeError("offline comparison failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live:
        evaluate("live")
    else:
        evaluate("template")
        evaluate("mock")
