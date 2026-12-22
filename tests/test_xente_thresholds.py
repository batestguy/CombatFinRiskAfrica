import pandas as pd
import pytest

from scripts.xente_thresholds import choose, daily_capacity, measure, route


def test_arrival_order_boundary_reset_and_overflow():
    batch = pd.DataFrame(dict(
        time=pd.to_datetime(["2019-01-02 10:00", "2019-01-02 10:00",
                             "2019-01-02 11:00", "2019-01-03 00:00"], utc=True),
        score=[.1, .5, .9, .7], customer=list("aabc")))
    assert route(batch, .5, 1).tolist() == [False, True, False, True]
    assert route(batch.iloc[:2], .5, 1).tolist() == [False, True]
    row = measure(batch, pd.Series([1, 0, 1, 1]), .5, 1)
    assert (row["hits"], row["missed"], row["false_alerts"]) == (1, 2, 1)
    assert row["blocked"] == row["blocked_flags"] == 1
    days = list(daily_capacity(batch, pd.Series([1, 0, 1, 1]), .5, 1))
    assert days[0]["full_utc"] == "2019-01-02T10:00:00+00:00"
    assert days[0]["blocked_flags"] == 1
    assert days[1]["full_utc"] and days[1]["blocked"] == 0
    assert pd.isna(measure(batch, pd.Series([0]*4), 1.01, 1)["precision"])
    with pytest.raises(ValueError):
        route(batch.iloc[::-1], .5, 1)


def test_cost_and_tie_breaks():
    rows = [dict(false_alerts=3, missed=0, reviews=4, cutoff=.1),
            dict(false_alerts=0, missed=1, reviews=0, cutoff=.5),
            dict(false_alerts=0, missed=1, reviews=0, cutoff=1.01)]
    assert choose(rows, 3) == 1.01
    assert choose(rows, 4) == .1
