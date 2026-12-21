import pandas as pd

from scripts.xente_ranking import eligible, evaluate, paired, select


def test_label_at_cutoff_is_unavailable():
    start = pd.Timestamp("2019-01-16", tz="UTC")
    for lag in (1, 7, 14):
        edge = start - pd.Timedelta(days=lag)
        times = pd.Series([edge - pd.Timedelta(seconds=1), edge, start])
        assert eligible(times, start, lag).tolist() == [True, False, False]


def test_daily_capacity_ties_and_repeat_customers():
    frame = pd.DataFrame(dict(day=[1, 1, 1, 2], customer=["a", "a", "b", "a"],
                              score=[4, 5, 4, 0], time=[1, 2, 1, 3], tie=[1, 2, 3, 4]))
    assert list(select(frame.iloc[::-1], "score", 2, False)) == [1, 0, 3]
    assert list(select(frame, "score", 2, True)) == [1, 2, 3]


def test_customer_day_coverage_does_not_credit_unselected_payment():
    frame = pd.DataFrame(dict(customer=["a", "a", "a"], day=[1, 1, 2],
                              flag=[0, 1, 1], alert=[True, False, False]))
    rows = []
    evaluate(frame, [], rows)
    assert rows == [[3, 1, 1, 2, 0, 1, 0, 1, 2, 1]]


def test_paired_hits_align_by_payment_and_exclude_false_alerts():
    frame = pd.DataFrame(dict(customer=["a", "a", "b"], flag=[1, 1, 0],
                              alert=[True, False, True]))
    reference = pd.Series([False, True, False], index=[2, 1, 0])
    assert paired(frame, reference) == [1, 1, 0, 0]
