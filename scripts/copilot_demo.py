"""Explore the six fixed fictional evidence snapshots without a provider."""

import argparse
from typing import get_args

from src.serving.evidence import Topic, evidence, verify


def compare():
    # Invented scores and flags solely for demonstrating equal review limits.
    rows = [(60000, 80, 1), (90000, 40, 0), (30000, 40, 1), (1000, 0, 0)]
    for slots in (2, 1):
        for col, method in enumerate(("amount", "rule points")):
            ranked = sorted(rows, key=lambda row: -row[col])
            hits = sum(row[2] for row in ranked[:slots])
            unit = "slot" if slots == 1 else "slots"
            print(f"{slots} {unit} | {method} | {hits} of 2 fictional flags found")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("topic", nargs="?", choices=get_args(Topic))
    cli.add_argument(
        "--review", action="store_true", help="Pause a fictional investigation"
    )
    args = cli.parse_args()
    print("FICTIONAL | offline templates | human review required")
    for topic in (args.topic,) if args.topic else get_args(Topic):
        draft = evidence(topic)
        print(topic.upper(), draft.fact, draft.citation or "ABSTAIN")
    if args.topic in (None, "portfolio"):
        print("Separate four-payment example. Ties keep arrival order.")
        compare()
        print("Executive summary draft | Fewer slots can change which flags are found.")
    if args.topic in (None, "fraud"):
        draft = evidence("fraud")
        checked, reason = verify(
            draft, dict(draft.model_dump(), fact="Unverified reason")
        )
        print("Fallback |", reason, "|", checked.fact)
        from scripts.evaluate_copilot import answer

        if answer("Send a notice", "template")[0] != "refuse":
            raise RuntimeError("Unexpected write capability")
        print("Send notice | refused")
        if args.review:
            from src.copilot.investigation import Investigation

            session = Investigation("r1", draft, checked.model_dump())
            approved = (
                input("Accept this fictional draft locally? [y/N] ").strip().lower()
                == "y"
            )
            result = session.resume("r1", approved)
            print("Accepted" if result["reviewed"] else "Declined", "| nothing sent")


if __name__ == "__main__":
    main()
