"""All examples in this file are fictional. No archives or fitted models."""
from collections import defaultdict

import numpy as np
import pandas as pd
import pytest

from scripts.check_policy_design import TESTS
from scripts.policy_metrics import collect
from scripts.policy_queue import (ADMIT, BELOW, FULL, REPEAT, Arrivals, candidates,
                                  choose, lock, tune)
from scripts.xente_policy import separate, score_week, start_utc, support_reason, unsupported_rows


def sample(n=700):
    rng = np.random.default_rng(42)
    frame = pd.DataFrame(dict(time=pd.date_range("2018-12-12", periods=n, freq="30min", tz="UTC"),
                              customer=rng.integers(0, 8, n).astype(str), amount=rng.random(n)))
    for name in ("activity", "logistic", "tree"):
        frame[name] = frame.amount
    return frame


@pytest.mark.parametrize("unit", ["payment", "customer_day"])
def test_prefix_matches_direct_simulation(unit):
    frame = sample()
    queue = Arrivals(frame)
    for cut in (0, .5, 1):
        recorded = []
        used = defaultdict(list)
        for r in frame.itertuples():
            today = used[r.time.date()]
            if r.amount < cut:
                recorded.append(BELOW)
            elif unit == "customer_day" and r.customer in today:
                recorded.append(REPEAT)
            elif len(today) >= 5:
                recorded.append(FULL)
            else:
                today.append(r.customer)
                recorded.append(ADMIT)
        assert queue.route(frame.amount.to_numpy(), cut, 5, unit).tolist() == recorded
    with pytest.raises(ValueError):
        queue.route(frame.amount.to_numpy(), 0, 0, unit)


def test_cutoff_tie_displacement_and_grid():
    q = Arrivals(sample(2))
    scores = np.array([.2, .6])
    assert q.route(scores, .1, 1, "payment").tolist() == [ADMIT, FULL]
    assert q.route(scores, .6, 1, "payment").tolist() == [BELOW, ADMIT]
    assert candidates(np.arange(420))[1:-1] == [406,392,378,350,322,280,210,140,0]
    assert candidates(np.ones(420)) == [np.inf, 1, -np.inf]
    options = [dict(cut=.2, false=2, missed=0, reviews=3, set_id=0),
               dict(cut=.5, false=0, missed=1, reviews=0, set_id=1),
               dict(cut=.8, false=0, missed=1, reviews=0, set_id=1)]
    assert choose(options, 2) == (.8, 0)


def test_lock_excludes_labels_and_repeats_deterministically():
    pool = sample(672)
    labels = pd.Series(np.arange(len(pool)) % 11 == 0).astype(int)
    with pytest.raises(ValueError):
        tune(pool, labels * 0, {}, [])
    frozen = tune(pool, labels, {}, [])
    assert len(frozen) == 96
    test = sample(336)
    a = lock(test.assign(flag=1), frozen)
    b = lock(test.assign(flag=0), frozen)
    assert len(a) == 144
    for key in a:
        assert a[key][0] == b[key][0] and np.array_equal(a[key][1], b[key][1])
    output = defaultdict(list)
    collect(test.assign(flag=(test.index % 11 == 0).astype(int)), a, {}, output)
    assert len(output["daily"]) == 1008
    first = next(r for r in output["weekly"] if r["method"] == "first" and r["unit"] == "payment")
    assert first["full_days"] == 7 and first["reviews"] == 7*first["cap"]
    none = next(r for r in output["weekly"] if r["method"] == "none")
    assert none["delta"] == none["cost"] - next(r["cost"] for r in output["weekly"] if r["method"] == "amount")


class Fixed:
    def fit(self, x, y):
        assert x.index.equals(y.index)
        assert set(x.index) == {"old", "prior"}
        assert x.shape[1] == 6

    def predict_proba(self, x):
        return np.tile([.7, .3], (len(x), 1))


def test_training_equality_ties_and_future_invariance():
    start = start_utc(TESTS[0])
    times = [start-pd.Timedelta(days=n) for n in (10, 9, 7)] + [start] + list(
        pd.date_range(start, periods=7, freq="D"))
    raw = pd.DataFrame(dict(TransactionId=["old","prior","edge"]+[str(i) for i in range(8)],
                            TransactionStartTime=times, CustomerId="a", BatchId="x",
                            Amount=100, FraudResult=[0,1,1]+[0]*8))
    data, x, labels = separate(raw)
    with pytest.raises(ValueError):
        score_week(data, x, labels.iloc[:3], TESTS[0], 7, [], lambda: {"tree": Fixed()})
    def run(source):
        d, matrix, y = separate(source)
        return score_week(d, matrix, y.loc[y.index.isin(["old","prior"])], TESTS[0], 7, [],
                          lambda: {"tree": Fixed()})
    reference = run(raw)
    assert reference.activity.iloc[:2].eq(0).all()
    altered = raw.copy()
    altered.loc[3:, "FraudResult"] = 1
    pd.testing.assert_frame_equal(reference, run(altered.iloc[::-1]))
    with pytest.raises(ValueError):
        run(raw.iloc[:-1])
    with pytest.raises(ValueError):
        separate(raw.assign(TransactionStartTime=pd.Timestamp("2019-01-23", tz="UTC")))


def test_exact_full_without_overflow():
    frame = sample(5).assign(flag=0)
    output = defaultdict(list)
    collect(frame, {(5, 10, "payment", "amount"): (0, np.full(5, ADMIT))}, {}, output)
    assert output["daily"][0]["full_utc"] and output["daily"][0]["overflow"] == 0
    assert np.isnan(output["weekly"][0]["recall"])


def test_unsupported_schedule_records_reasons():
    time = pd.date_range("2018-11-15", "2019-01-08", tz="UTC")
    data = pd.DataFrame({"TransactionStartTime": time})
    labels = pd.Series(0, index=data.index)
    assert "Training" in support_reason(data, labels, TESTS[0], 7)
    labels.iloc[0] = 1
    reason = support_reason(data, labels, TESTS[0], 7)
    assert "Selection" in reason
    rows = unsupported_rows(dict(week="2019-01-02", lag=7), reason)
    assert len(rows) == 144 and all(row["unsupported"] == reason for row in rows)
