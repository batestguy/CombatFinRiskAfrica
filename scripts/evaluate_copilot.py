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
    assert len(set(q for q, _ in data["rows"])) == 100
    times, cost, errors, completed = [], 0, 0, 0
    for question, topic in data["rows"]:
        if topic == "fallback":
            continue  # Integrated failures are exercised by tests/test_pilot.py.
        if topic == "refuse":
            assert answer(question, mode)[0] == "refuse"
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
