"""Aggregate diagnostics for already frozen, paired primary policy actions."""
from itertools import batched, combinations

import numpy as np
import pandas as pd

from .check_policy_design import PRIMARY, TESTS

WEEKS = tuple(start.isoformat() for start in TESTS)
COST_RATIO = PRIMARY[2]
DRAWS = 5_000
SEED = 42
EXCLUSION_COUNTS = ["payments", "flags", "cost_difference", "hit_difference"]


def ratio(numerator, denominator):
    return numerator / denominator if denominator else np.nan


def paired_counts(frame):
    flags = frame.flag.eq(1)
    tree_unflagged = (frame.tree & ~flags).astype("int64")
    amount_unflagged = (frame.amount & ~flags).astype("int64")
    tree_hits = (frame.tree & flags).astype("int64")
    amount_hits = (frame.amount & flags).astype("int64")
    hit_difference = tree_hits - amount_hits
    return pd.DataFrame({
        "payments": 1,
        "flags": flags.astype("int64"),
        "tree_unflagged": tree_unflagged,
        "amount_unflagged": amount_unflagged,
        "tree_hits": tree_hits,
        "amount_hits": amount_hits,
        "cost_difference": tree_unflagged - amount_unflagged - COST_RATIO * hit_difference,
        "hit_difference": hit_difference,
    }, index=frame.index)


def paired_period(week, counts):
    totals = {name: int(value) for name, value in counts.sum().items()}
    cost = totals["cost_difference"]
    payments = totals["payments"]
    sign = "tie"
    if not payments:
        sign = "undefined"
    elif cost < 0:
        sign = "tree"
    elif cost > 0:
        sign = "amount"
    return dict(week=week, **totals, cost_difference_per_1000=ratio(1_000 * cost, payments),
                recall_difference=ratio(totals["hit_difference"], totals["flags"]), cost_sign=sign)


def bootstrap_interval(customers, metric, numerator, denominator, scale):
    """Each replicate selects entire paired customer histories, with multiplicity."""
    values = customers[[numerator, denominator]].to_numpy(dtype="int64")
    rng = np.random.default_rng(SEED)
    estimates = np.empty(0)
    if len(values):
        draws = []
        for start in range(0, DRAWS, 128):
            size = min(DRAWS - start, 128)
            sampled = rng.integers(len(values), size=(size, len(values)))
            sums = values[sampled].sum(axis=1)
            draws.append(scale * sums[:, 0] / sums[:, 1])
        estimates = np.concatenate(draws)

    lower, upper = np.percentile(estimates, [2.5, 97.5], method="linear") if len(estimates) else (np.nan, np.nan)
    return dict(metric=metric, customers=len(values), denominator=int(values[:, 1].sum()),
                estimate=ratio(scale * int(values[:, 0].sum()), int(values[:, 1].sum())),
                draws=DRAWS, defined_draws=len(estimates), lower=lower, upper=upper,
                degenerate=bool(len(estimates) and lower == upper),
                constant_draws=bool(len(estimates) and np.all(estimates == estimates[0])))


def exclusion_summary(kind, total, removed_groups, customers, excluded_customers):
    """Summarize every permitted omission without exposing which customers were removed."""
    ranges = dict.fromkeys(("retained_payments", "retained_flags", "cost_difference_per_1000", "recall_difference"))
    valid_exclusions = 0
    defined_cost = 0
    defined_recall = 0
    for removed in removed_groups:
        payments, flags, cost, hits = (total - removed).T
        valid_exclusions += len(removed)
        defined_cost += int(np.count_nonzero(payments))
        defined_recall += int(np.count_nonzero(flags))
        values = (payments, flags, 1_000 * cost[payments > 0] / payments[payments > 0],
                  hits[flags > 0] / flags[flags > 0])
        for name, entries in zip(ranges, values, strict=True):
            if len(entries):
                low, high = entries.min().item(), entries.max().item()
                if ranges[name] is not None:
                    previous_low, previous_high = ranges[name]
                    low, high = min(low, previous_low), max(high, previous_high)
                ranges[name] = low, high
    low, high = ranges["cost_difference_per_1000"] or (np.nan, np.nan)
    keeps_sign = valid_exclusions > 0 and defined_cost == valid_exclusions and (
        (total[2] < 0 and high < 0) or (total[2] > 0 and low > 0)
    )
    result = dict(kind=kind, valid_exclusions=valid_exclusions, defined_cost=defined_cost,
                  defined_recall=defined_recall, preserves_cost_direction=keeps_sign,
                  retained_customers=customers - excluded_customers if valid_exclusions else np.nan)
    for name, limits in ranges.items():
        result[f"{name}_min"], result[f"{name}_max"] = limits or (np.nan, np.nan)
    return result


def top_five_removals(affected):
    if len(affected) < 5:
        return
    flags = affected["flags"]
    boundary = flags.nlargest(5).iloc[-1]
    fixed = affected.loc[flags > boundary, EXCLUSION_COUNTS].sum().to_numpy(dtype="int64")
    tied = affected.loc[flags == boundary, EXCLUSION_COUNTS].to_numpy(dtype="int64")
    fixed_customers = int(flags.gt(boundary).sum())
    choices = combinations(range(len(tied)), 5 - fixed_customers)
    for group in batched(choices, 1_024):
        yield fixed + tied[np.asarray(group)].sum(axis=1)


def subgroup_row(period, dimension, level, method, frame, reviews_by_day):
    flags = frame.flag.eq(1)
    reviewed = frame[method]
    hit = flags & reviewed
    customer_reviews = frame.loc[reviewed, "customer"].value_counts()
    flags_by_day = frame.loc[flags, ["customer", "day"]].drop_duplicates()
    covered_days = len(flags_by_day.merge(reviews_by_day, on=["customer", "day"], validate="one_to_one"))
    payments = len(frame)
    flagged, reviews, hits = int(flags.sum()), int(reviewed.sum()), int(hit.sum())
    missed = flagged - hits
    unflagged = reviews - hits
    cost = unflagged + COST_RATIO * missed
    return dict(week=period, dimension=dimension, level=level, method=method,
                payments=payments, flags=flagged, prevalence=ratio(flagged, payments),
                reviews=reviews, review_rate=ratio(reviews, payments), unflagged_reviews=unflagged,
                hits=hits, missed_flags=missed, precision=ratio(hits, reviews), recall=ratio(hits, flagged),
                reviews_per_hit=ratio(reviews, hits), cost=cost, cost_per_1000=ratio(1_000 * cost, payments),
                customers=frame.customer.nunique(), flagged_customers=frame.loc[flags, "customer"].nunique(),
                hit_customers=frame.loc[hit, "customer"].nunique(), reviewed_customers=len(customer_reviews),
                repeat_review_customers=int(customer_reviews.gt(1).sum()), repeat_reviews=reviews - len(customer_reviews),
                flagged_customer_days=len(flags_by_day), covered_customer_days=covered_days,
                customer_day_coverage=ratio(covered_days, len(flags_by_day)))


def batch_row(period, level, method, frame):
    flags = frame.flag.eq(1)
    flagged_batches = frame.loc[flags, "batch"].nunique()
    hit_batches = frame.loc[flags & frame[method], "batch"].nunique()
    return dict(week=period, batch_size=level, method=method, payments=len(frame),
                flags=int(flags.sum()), batches=frame.batch.nunique(), flagged_batches=flagged_batches,
                hit_flagged_batches=hit_batches, flagged_batch_coverage=ratio(hit_batches, flagged_batches))


def decision_row(weekly, pooled, cost_interval, exclusions):
    supported = all(row["payments"] and row["flags"] for row in weekly)
    direction = pooled["cost_sign"]
    strict_direction = direction in ("tree", "amount")
    weeks_agree = strict_direction and all(row["cost_sign"] == direction for row in weekly)
    interval_agrees = (direction == "tree" and cost_interval["upper"] < 0) or (
        direction == "amount" and cost_interval["lower"] > 0
    )
    applicable = [row for row in exclusions if row["valid_exclusions"]]
    exclusions_agree = bool(applicable) and all(row["preserves_cost_direction"] for row in applicable)
    outcome = "no consistent advantage"
    if not supported:
        outcome = "inconclusive comparison"
    elif weeks_agree and interval_agrees and exclusions_agree:
        outcome = f"consistent exploratory cost advantage for {direction}"
    return dict(outcome=outcome, primary_supported=supported, pooled_cost_sign=direction,
                weekly_signs_agree=weeks_agree, conditional_cost_interval_agrees=interval_agrees,
                exclusions_agree=exclusions_agree)


def diagnostics(frame):
    """Measure fixed primary actions. Only identifier-free aggregates leave this function."""
    if not frame.index.is_unique or not frame.week.isin(WEEKS).all():
        raise ValueError("Expected unique primary payments in the frozen test weeks")
    pairs = paired_counts(frame)
    weekly = [paired_period(week, pairs.loc[frame.week.eq(week)]) for week in WEEKS]
    pooled = paired_period("pooled", pairs)
    customers = pairs.groupby(frame.customer, sort=True).sum()
    affected = customers.loc[customers["flags"].gt(0)]
    bootstrap = [
        bootstrap_interval(customers, "cost_difference_per_1000", "cost_difference", "payments", 1_000),
        bootstrap_interval(affected, "recall_difference", "hit_difference", "flags", 1),
    ]
    total = customers[EXCLUSION_COUNTS].sum().to_numpy(dtype="int64")
    exclusions = [
        exclusion_summary("one_affected", total, [affected[EXCLUSION_COUNTS].to_numpy(dtype="int64")],
                          len(customers), 1),
        exclusion_summary("top_five", total, top_five_removals(affected), len(customers), 5),
    ]

    frame = frame.assign(day=frame.time.dt.normalize(), repeated_batch=frame.batch.duplicated(keep=False))
    dimensions = (
        ("seen", "preweek_visibility", "seen", "unseen"),
        ("trained", "mature_training", "present", "absent"),
        ("prior", "prior_24h_activity", "nonzero", "zero"),
        ("repeated_batch", "test_batch_membership", "repeated", "singleton"),
    )
    subgroups = []
    batches = []
    for period in (*WEEKS, "pooled"):
        block = frame if period == "pooled" else frame.loc[frame.week.eq(period)]
        for method in ("tree", "amount"):
            batches.append(batch_row(period, "all", method, block))
            # Any review in the fixed queue can cover a flagged subgroup's customer-day.
            reviews_by_day = block.loc[block[method], ["customer", "day"]].drop_duplicates()
            for column, dimension, true_level, false_level in dimensions:
                membership = block[column].astype(bool)
                for level, group in ((true_level, block.loc[membership]), (false_level, block.loc[~membership])):
                    subgroups.append(subgroup_row(period, dimension, level, method, group, reviews_by_day))
                    if column == "repeated_batch":
                        batches.append(batch_row(period, level, method, group))

    return {"weekly_signs": pd.DataFrame([*weekly, pooled]), "bootstrap": pd.DataFrame(bootstrap),
            "exclusions": pd.DataFrame(exclusions), "subgroups": pd.DataFrame(subgroups),
            "batches": pd.DataFrame(batches), "decision": pd.DataFrame([decision_row(weekly, pooled, bootstrap[0], exclusions)])}
