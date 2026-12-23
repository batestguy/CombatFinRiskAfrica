"""Summarise development admissions separately from simulated demo closures."""
from itertools import product
from pathlib import Path
import re

import pandas as pd


PRIVATE = Path(__file__).resolve().parents[1] / "data/private"


def admissions():
    daily = pd.read_csv(PRIVATE / "policy_v1/daily.csv")
    rows = daily.query("lag == 7 and ratio == 10 and unit == 'payment' "
                       "and method in ['amount', 'tree']").copy()
    keys = ["method", "cap"]
    dates = pd.date_range("2019-01-02", periods=21).strftime("%Y-%m-%d")
    expected = pd.MultiIndex.from_product([["amount", "tree"], [5, 10, 20], dates])
    if not rows.set_index(keys + ["day"]).sort_index().index.equals(expected):
        raise ValueError("Unexpected daily schedule")
    rows["full"] = rows.unused.eq(0)
    rows["idle"] = rows.reviews.eq(0)
    if (rows.overflow.gt(0) & ~rows.full).any() or (rows.overflow_flags > rows.overflow).any():
        raise ValueError("Inconsistent overflow")
    summary = rows.groupby(keys).agg(
        admissions=("reviews", "sum"), peak=("reviews", "max"), idle_days=("idle", "sum"),
        full_days=("full", "sum"), unused=("unused", "sum"), overflow=("overflow", "sum"),
        overflow_flags=("overflow_flags", "sum"), hits=("hits", "sum"))
    return summary, rows[rows.full]


def demo():
    report = (PRIVATE / "review_capacity.md").read_text(encoding="utf-8")
    cases = int(re.search(r"(\d+) simulated cases", report)[1])
    records = [[field.strip() for field in line.strip("|").split("|")]
               for line in report.splitlines() if re.match(r"^\| \d", line)]
    frame = pd.DataFrame(records, columns=["seats", "minutes", "pause", "late", "wait_seconds"])
    frame = frame.astype({"seats": int, "minutes": int, "late": int, "wait_seconds": float})
    scenarios = set(product([1, 2], [5, 10, 15], ["False", "True"]))
    if len(frame) != 12 or set(zip(frame.seats, frame.minutes, frame.pause)) != scenarios:
        raise ValueError("Incomplete demo scenarios")
    if cases <= 0 or not frame.late.between(0, cases).all() or not frame.wait_seconds.ge(0).all():
        raise ValueError("Invalid demo totals")
    return frame.assign(cases=cases, late_percent=100 * frame.late / cases)


if __name__ == "__main__":
    summary, full = admissions()
    closures = demo()
    output = PRIVATE / "capacity_review"
    output.mkdir(exist_ok=True)
    summary.to_csv(output / "admissions.csv")
    full.to_csv(output / "full_days.csv", index=False)
    closures.to_csv(output / "demo.csv", index=False)
    print("Checked 126 policy days and 12 separate demo scenarios.")
