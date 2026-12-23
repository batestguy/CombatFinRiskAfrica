"""Check and compare saved primary queue aggregates without rescoring."""
from pathlib import Path

import pandas as pd

from .audit_review_burden import validate_source


PRIVATE = Path(__file__).resolve().parents[1] / "data/private"
KEY = ["week", "dimension", "level"]
COUNTS = ["payments", "flags", "reviews", "hits", "missed_flags", "unflagged_reviews"]


def review(source):
    validate_source(source / "subgroups.csv")
    groups = pd.read_csv(source / "subgroups.csv")
    weekly = pd.read_csv(source / "weekly.csv")
    pooled = pd.read_csv(source / "pooled.csv").assign(week="pooled")
    totals = pd.concat([weekly, pooled]).query(
        "lag == 7 and cap == 10 and ratio == 10 and unit == 'payment' "
        "and method in ['tree', 'amount']"
    ).rename(columns={"missed": "missed_flags", "unflagged": "unflagged_reviews"})
    index = ["week", "method"]
    reference = totals.set_index(index)[COUNTS].sort_index()
    if len(groups) != 64 or len(reference) != 8 or groups.duplicated(KEY + ["method"]).any():
        raise ValueError("Unexpected primary comparison keys")
    for _, block in groups.groupby("dimension"):
        pd.testing.assert_frame_equal(block.groupby(index)[COUNTS].sum(), reference)
    by_level = ["dimension", "level", "method"]
    weeks = groups[groups.week != "pooled"]
    combined = groups[groups.week == "pooled"].set_index(by_level)
    pd.testing.assert_frame_equal(weeks.groupby(by_level)[COUNTS].sum(),
                                  combined[COUNTS].sort_index())
    if not (groups.reviews - groups.reviewed_customers).equals(groups.repeat_reviews):
        raise ValueError("Inconsistent repeat reviews")
    if not ((groups.hits + groups.missed_flags).equals(groups["flags"]) and
            (groups.hits + groups.unflagged_reviews).equals(groups.reviews)):
        raise ValueError("Inconsistent flag or review counts")
    rates = {
        "reviews_per_1000_payments": (groups.reviews, groups.payments),
        "reviewed_per_1000_customers": (groups.reviewed_customers, groups.customers),
        "repeat_reviews_per_1000_customers": (groups.repeat_reviews, groups.customers),
        "reviews_per_1000_unflagged": (groups.unflagged_reviews, groups.payments - groups["flags"]),
        "misses_per_1000_flags": (groups.missed_flags, groups["flags"]),
    }
    for name, (numerator, denominator) in rates.items():
        groups[name] = 1000 * numerator / denominator.where(denominator > 0)
    tree, amount = (groups[groups.method == method].set_index(KEY).sort_index()
                    for method in ("tree", "amount"))
    population = ["payments", "flags", "customers", "flagged_customers", "flagged_customer_days"]
    pd.testing.assert_frame_equal(tree[population], amount[population])
    metrics = [*rates, "customer_day_coverage", "repeat_review_customers", "missed_flags"]
    return groups, tree[metrics] - amount[metrics]


if __name__ == "__main__":
    burden, differences = review(PRIVATE / "policy_v1")
    output = PRIVATE / "fairness"
    output.mkdir(exist_ok=True)
    burden.to_csv(output / "burden.csv", index=False, na_rep="NA")
    differences.to_csv(output / "tree_minus_amount.csv", na_rep="NA")
    print("Verified 64 subgroup rows and 32 matched comparisons.")
