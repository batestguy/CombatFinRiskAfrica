"""Fictional transactions only, with precomputed admissions."""
from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from scripts.policy_diagnostics import WEEKS, diagnostics


def fictional_row(week, customer, batch, flag, tree, amount, **attributes):
    return dict(week=week, time=pd.Timestamp(week, tz="UTC"), customer=customer, batch=batch,
                flag=flag, tree=tree, amount=amount, seen=False, trained=False, prior=0) | attributes


def fictional_frame(rows):
    return pd.DataFrame(rows, index=pd.Index([f"fictional-payment-{i}" for i in range(len(rows))],
                                             name="TransactionId"))


def favourable_tree():
    rows = []
    for i, week in enumerate(WEEKS):
        rows.extend([
            fictional_row(week, f"fictional-flagged-{i}-first", "fictional-shared-batch", 1, True, False),
            fictional_row(week, f"fictional-flagged-{i}-second", f"fictional-single-batch-{i}", 1, True, False),
            fictional_row(week, "fictional-neutral-customer", f"fictional-neutral-batch-{i}", 0, False, False),
        ])
    return fictional_frame(rows)


def test_paired_cost_and_bootstrap_match_direct_customer_draws():
    frame = favourable_tree()
    frame.loc[frame.index[3], "customer"] = frame.iloc[0].customer
    frame.loc[frame.index[4], "amount"] = True
    frame.loc[frame.index[8], "tree"] = True
    result = diagnostics(frame)
    weekly = result["weekly_signs"].set_index("week")
    assert weekly.loc[list(WEEKS), "cost_difference"].tolist() == [-20, -10, -19]
    assert weekly.loc["pooled", "cost_difference_per_1000"] == pytest.approx(-49_000 / 9)

    # Alphabetical customer order: 0-first, 0-second, 1-second, 2-first, 2-second, neutral.
    samples = [
        ([-20, -10, 0, -10, -10, 1], [2, 1, 1, 1, 1, 3], 1_000),
        ([2, 1, 0, 1, 1], [2, 1, 1, 1, 1], 1),
    ]
    for row, (numerator, denominator, scale) in zip(result["bootstrap"].itertuples(), samples, strict=True):
        draws = np.random.default_rng(42).integers(len(numerator), size=(5_000, len(numerator)))
        values = scale * np.asarray(numerator)[draws].sum(axis=1) / np.asarray(denominator)[draws].sum(axis=1)
        assert row.defined_draws == 5_000
        assert row.customers == len(numerator)
        assert (row.lower, row.upper) == pytest.approx(np.percentile(values, [2.5, 97.5]))

    shuffled = diagnostics(frame.sample(frac=1, random_state=5))
    for name, table in result.items():
        pd.testing.assert_frame_equal(table, shuffled[name])


def test_every_valid_top_five_tie_is_included_and_zero_cost_breaks_direction():
    rows = []
    flag_counts = dict(a=3, b=2, c=1, d=1, e=1, f=1, g=1)
    for i, (customer, count) in enumerate(flag_counts.items()):
        for j in range(count):
            rows.append(fictional_row(WEEKS[(i + j) % 3], customer, f"{customer}-{j}", 1,
                                      customer != "g", customer == "g"))
    rows.append(fictional_row(WEEKS[1], "c", "c-unflagged", 0, False, False))
    frame = fictional_frame(rows)
    report = diagnostics(frame)["exclusions"].set_index("kind")
    top_five = report.loc["top_five"]

    costs, recalls, retained_payments = [], [], []
    for group in combinations("cdefg", 3):
        retained = frame.loc[~frame.customer.isin(("a", "b", *group))]
        flagged = retained.flag.eq(1)
        extra_hits = (retained.tree & flagged).sum() - (retained.amount & flagged).sum()
        costs.append(-10_000 * extra_hits / len(retained))
        recalls.append(extra_hits / retained.flag.sum())
        retained_payments.append(len(retained))
    assert top_five.valid_exclusions == 10
    assert top_five.defined_cost == top_five.defined_recall == 10
    assert top_five.retained_customers == 2
    assert top_five.retained_flags_min == top_five.retained_flags_max == 2
    assert (top_five.retained_payments_min, top_five.retained_payments_max) == (min(retained_payments), max(retained_payments))
    assert (top_five.cost_difference_per_1000_min, top_five.cost_difference_per_1000_max) == (min(costs), 0)
    assert (top_five.recall_difference_min, top_five.recall_difference_max) == (min(recalls), max(recalls))
    assert not top_five.preserves_cost_direction
    assert report.loc["one_affected", "valid_exclusions"] == 7


def test_strict_decision_handles_both_directions_weekly_ties_and_unsupported_weeks():
    frame = favourable_tree()
    decision = diagnostics(frame)["decision"].iloc[0]
    assert decision.outcome == "consistent exploratory cost advantage for tree"
    assert decision.weekly_signs_agree and decision.conditional_cost_interval_agrees and decision.exclusions_agree

    swapped = frame.assign(amount=frame.tree, tree=frame.amount)
    assert diagnostics(swapped)["decision"].outcome.item() == "consistent exploratory cost advantage for amount"

    tied = frame.assign(amount=frame.amount | (frame.week.eq(WEEKS[0]) & frame.tree))
    tied_result = diagnostics(tied)
    assert tied_result["weekly_signs"].cost_sign.tolist() == ["tie", "tree", "tree", "tree"]
    assert tied_result["decision"].outcome.item() == "no consistent advantage"

    unsupported = frame.assign(flag=frame.flag.where(frame.week.ne(WEEKS[0]), 0))
    assert diagnostics(unsupported)["decision"].outcome.item() == "inconclusive comparison"
    missing = diagnostics(frame.loc[frame.week.ne(WEEKS[0])])
    assert missing["weekly_signs"].iloc[0].cost_sign == "undefined"
    assert missing["decision"].outcome.item() == "inconclusive comparison"


def test_degenerate_recall_and_undefined_exclusions_are_explicit():
    frame = favourable_tree().assign(customer="fictional-single-customer")
    result = diagnostics(frame)
    interval = result["bootstrap"].set_index("metric").loc["recall_difference"]
    assert interval.degenerate and interval.constant_draws and interval.lower == interval.upper == 1
    leave_one = result["exclusions"].set_index("kind").loc["one_affected"]
    assert leave_one.valid_exclusions == 1
    assert leave_one.defined_cost == leave_one.defined_recall == leave_one.retained_payments_min == 0
    assert pd.isna(leave_one.cost_difference_per_1000_max)
    assert not leave_one.preserves_cost_direction
    assert result["decision"].outcome.item() == "no consistent advantage"

    unflagged = fictional_frame([fictional_row(WEEKS[0], "fictional-other", "fictional-other-batch", 0, False, True)])
    retained = diagnostics(pd.concat([frame, unflagged.set_axis(["fictional-extra-payment"])]))
    omission = retained["exclusions"].set_index("kind").loc["one_affected"]
    assert omission.defined_recall == 0 and pd.isna(omission.recall_difference_min)
    assert omission.preserves_cost_direction

    no_flags = diagnostics(frame.assign(flag=0))["bootstrap"].set_index("metric").loc["recall_difference"]
    assert no_flags.defined_draws == 0 and pd.isna(no_flags.lower) and pd.isna(no_flags.upper)


def test_fixed_subgroups_distinguish_batch_hits_customer_days_and_repeat_reviews():
    early, middle, late = WEEKS
    frame = fictional_frame([
        fictional_row(early, "fictional-a", "fictional-batch-shared", 1, True, False, seen=True),
        fictional_row(early, "fictional-a", "fictional-batch-single", 0, True, True, seen=True, prior=1),
        fictional_row(middle, "fictional-b", "fictional-batch-shared", 1, True, False, prior=2),
        fictional_row(late, "fictional-a", "fictional-batch-distinct", 1, False, True, seen=True, trained=True),
    ])
    result = diagnostics(frame)
    subgroups = result["subgroups"].set_index(["week", "dimension", "level", "method"])
    repeated = subgroups.loc[(early, "test_batch_membership", "repeated", "tree")]
    assert repeated.payments == repeated["flags"] == repeated.hits == 1
    tree_seen = subgroups.loc[(early, "preweek_visibility", "seen", "tree")]
    assert tree_seen.reviews == 2 and tree_seen.repeat_review_customers == tree_seen.repeat_reviews == 1
    amount_seen = subgroups.loc[(early, "preweek_visibility", "seen", "amount")]
    assert amount_seen.hits == amount_seen.hit_customers == 0
    assert amount_seen.flagged_customer_days == amount_seen.covered_customer_days == 1
    amount_zero_prior = subgroups.loc[(early, "prior_24h_activity", "zero", "amount")]
    assert amount_zero_prior.reviews == 0 and amount_zero_prior.covered_customer_days == 1
    empty = subgroups.loc[(early, "mature_training", "present", "tree")]
    assert empty.payments == 0 and pd.isna(empty.recall) and pd.isna(empty.cost_per_1000)

    batches = result["batches"].set_index(["week", "batch_size", "method"])
    pooled_tree = batches.loc[("pooled", "repeated", "tree")]
    assert pooled_tree["flags"] == 2 and pooled_tree.flagged_batches == pooled_tree.hit_flagged_batches == 1
    assert batches.loc[(early, "all", "amount"), "hit_flagged_batches"] == 0
    for output in result.values():
        assert "fictional-" not in output.to_csv(index=False)


def test_duplicate_primary_payment_key_stops_diagnostics():
    frame = favourable_tree()
    with pytest.raises(ValueError, match="unique primary payments"):
        diagnostics(pd.concat([frame, frame.iloc[:1]]))
