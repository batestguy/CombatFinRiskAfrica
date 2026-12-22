"""Fictional payments only."""
import pandas as pd
import pytest

from scripts.audit_integrity import (
    FIELDS, WIDE, credit_counts, groups, history_sensitivity, measures, prepare,
)


def fixture():
    rows = []
    for index, time in enumerate(["2019-01-02T00:00:00Z", "2019-01-02T00:00:00Z",
                                  "2019-01-02T01:00:00Z", "2019-01-02T01:00:01Z",
                                  "2019-01-03T00:00:00Z", "2019-01-03T00:00:01Z",
                                  "2019-01-23T00:00:00Z"]):
        row = dict.fromkeys(FIELDS, "fixture")
        row.update(TransactionId=str(index), Amount="-49999.50", Value="50000",
                   TransactionStartTime=time, CurrencyCode="UGX", CountryCode="256",
                   FraudResult=str(int(index == 1)))
        rows.append(row)
    return pd.DataFrame(rows)


def test_exact_units_and_cutoff():
    data = prepare(fixture())
    assert len(data) == 6 and data.Amount.eq(-4999950).all()
    summary = measures(data)
    assert summary["fractional"] == summary["small_gap"] == (6, 1)
    assert summary["value_threshold_changed"] == summary["rounding_threshold_changed"] == (6, 1)
    assert summary["large_gap"] == (0, 0)


def test_grouping_ignores_outcomes_and_preserves_rows():
    raw = fixture()
    data = prepare(raw)
    result = groups(data, WIDE)
    assert (result["rows"], result["groups"], result["mixed_flags"]) == (2, 1, 1)
    assert groups(data, ["BatchId"])["multi_time"] == 1
    assert len(data) == 6


def test_strict_history_includes_lower_edge_and_excludes_peers():
    data = prepare(fixture())
    expected = history_sensitivity(data)
    assert expected[1].tolist() == [False, False, True, False, False, False]
    assert expected[24].tolist() == [False, False, True, True, True, False]
    for hours, flag in history_sensitivity(data.iloc[::-1]).items():
        assert flag.sort_index().equals(expected[hours])
    data.loc[2, "CustomerId"] = "other"
    assert not history_sensitivity(data)[1].any()


@pytest.mark.parametrize("field,value", [
    ("Amount", "1.001"), ("Amount", "NaN"), ("Value", "-1"), ("CustomerId", " "),
    ("TransactionId", "1"), ("CurrencyCode", "USD"), ("FraudResult", "2"),
    ("TransactionStartTime", "2019-01-01T00:00:00"), ("BatchId", None),
])
def test_invalid_input(field, value):
    raw = fixture()
    raw.loc[0, field] = value
    with pytest.raises(ValueError):
        prepare(raw)


def test_schema_drift():
    with pytest.raises(ValueError):
        prepare(fixture().drop(columns="Value"))


def test_credit_proxy_is_strict_and_validates_parsed_dates():
    dates = ["2017-07-01", "2017-07-16"]
    loans = pd.DataFrame(dict(customerid=["a", "b"], systemloanid=[1, 2],
                              creationdate=dates, approveddate=dates,
                              termdays=[15, 30], good_bad_flag=["Bad", "Good"]))
    assert credit_counts(loans).loc[False, "Bad"] == 1
    assert credit_counts(loans.assign(termdays=[14, 30])).loc[True, "Bad"] == 1
    for invalid in (loans.assign(approveddate="NaT"), loans.assign(termdays=1.5),
                    loans.assign(termdays=float("inf"))):
        with pytest.raises(ValueError):
            credit_counts(invalid)
