"""Independent checks of saved development aggregates. No model or source data access."""
import csv
from itertools import product
from math import isclose
from pathlib import Path

PRIVATE = Path(__file__).resolve().parents[1] / "data/private"
WEEKS = ("2019-01-02", "2019-01-09", "2019-01-16", "pooled")
LEVELS = {
    "preweek_visibility": ("unseen", "seen"),
    "mature_training": ("absent", "present"),
    "prior_24h_activity": ("zero", "nonzero"),
    "test_batch_membership": ("repeated", "singleton"),
}
METHODS = ("amount", "tree")


def keyed(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    records = {(r["week"], r["dimension"], r["level"], r["method"]): r for r in rows}
    expected = {(w, d, level, m) for w, d, m in product(WEEKS, LEVELS, METHODS)
                for level in LEVELS[d]}
    if len(records) != len(rows) or records.keys() != expected:
        raise ValueError("Incomplete or duplicate comparison keys")
    return records


def rates(row):
    n, f, r, hits, people, reached, repeated, extra, days, covered = (
        int(row[name]) for name in (
            "payments", "flags", "reviews", "hits", "customers", "reviewed_customers",
            "repeat_review_customers", "repeat_reviews", "flagged_customer_days",
            "covered_customer_days"))
    flagged_people = int(row["flagged_customers"])
    hit_people = int(row["hit_customers"])
    if not (0 <= hit_people <= min(hits, reached, flagged_people, covered)
            and 0 <= flagged_people <= min(people, days)
            and bool(flagged_people) == bool(f) and bool(hit_people) == bool(hits)
            and 0 <= hits <= min(f, r) <= max(f, r) <= n and 0 <= r - hits <= n - f
            and 0 <= repeated <= reached <= min(people, r) and people <= n
            and extra == r - reached and repeated <= extra and bool(extra) == bool(repeated)
            and bool(r) == bool(reached) and 0 <= covered <= days <= f
            and int(row["missed_flags"]) == f - hits and int(row["unflagged_reviews"]) == r - hits):
        raise ValueError("Impossible subgroup counts")
    pairs = {
        "reviews_per_1000_payments": (r, n),
        "reviewed_per_1000_customers": (reached, people),
        "repeat_reviews_per_1000_customers": (extra, people),
        "reviews_per_1000_unflagged": (r - hits, n - f),
        "misses_per_1000_flags": (f - hits, f),
        "customer_day_coverage": (covered, days),
        "people_reviewed_twice_or_more_per_1000_customers": (repeated, people),
    }
    return {name: (num * (1 if name == "customer_day_coverage" else 1000) / den
                   if den else None) for name, (num, den) in pairs.items()}


def validate_source(path):
    records = keyed(path)
    for row in records.values():
        coverage = rates(row)["customer_day_coverage"]
        value = row["customer_day_coverage"]
        if not (value in ("", "NA") if coverage is None else isclose(float(value), coverage)):
            raise ValueError("Inconsistent customer-day coverage")
    return records


def audit():
    raw = validate_source(PRIVATE / "policy_v1/subgroups.csv")
    saved = keyed(PRIVATE / "fairness/burden.csv")
    computed = {}
    for key, row in raw.items():
        computed[key] = rates(row)
        if rates(saved[key]) != computed[key]:
            raise ValueError("Saved group counts imply different rates")
        for name, value in computed[key].items():
            if name.startswith("people_"):
                continue
            reported = saved[key][name]
            if not (reported in ("", "NA") if value is None else isclose(float(reported), value)):
                raise ValueError(f"Rate mismatch in {name}")
        if row["missed_flags"] != raw[(*key[:3], "amount")]["missed_flags"]:
            raise ValueError("Recheck the missed-flag comparison")
    results = []
    for week, dimension, method in product(WEEKS, LEVELS, METHODS):
        left, right = LEVELS[dimension]
        a, b = (computed[week, dimension, level, method] for level in (left, right))
        for name, first in a.items():
            second = b[name]
            gap = None if first is None or second is None else first - second
            results.append((week, dimension, method, left, right, name, first, second, gap))
            if dimension != "preweek_visibility":
                continue
            if name in ("reviews_per_1000_payments", "reviewed_per_1000_customers"):
                if week != "pooled" and not (gap is not None and gap > 0):
                    raise ValueError("Recheck weekly visibility claim")
            if name == "reviews_per_1000_unflagged" and week in (WEEKS[2], "pooled"):
                if gap is None or (gap >= 0 if week == WEEKS[2] else gap <= 0):
                    raise ValueError("Recheck reversal claim")
    with (PRIVATE / "fairness/independent_gaps.csv").open("w", newline="", encoding="utf8") as out:
        writer = csv.writer(out)
        writer.writerow(("week", "dimension", "method", "first", "second", "metric",
                         "first_rate", "second_rate", "first_minus_second"))
        writer.writerows(results)
    print("Verified 64 groups, 32 matched missed-flag counts and weekly report claims.")


if __name__ == "__main__":
    audit()
