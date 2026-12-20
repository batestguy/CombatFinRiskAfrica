import pandas as pd
import pytest

from scripts.xente_quality import END, FIELDS, INPUTS, development, features


def sample():
    d = pd.DataFrame(1, index=range(6), columns=FIELDS)
    d["TransactionId"] = range(6)
    d["CustomerId"] = [1, 1, 2, 1, 1, 1]
    d["TransactionStartTime"] = [
        (END + pd.Timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for h in (-25, -2, -2, -1, -1, 0)
    ]
    return d.assign(CurrencyCode="UGX", CountryCode=256, Amount=-5)


def test_strict_windows_and_future_exclusion():
    events = development(sample())[INPUTS]
    assert len(events) == 5
    out = features(events)
    assert out.loc[3].tolist() == [5, 1, 23, 1, 1, 2]
    assert out.loc[4, "prior_1h"] == 1
    assert out.loc[2, "prior_24h"] == 0
    pd.testing.assert_frame_equal(out, features(events.iloc[::-1]).sort_index())
    pd.testing.assert_frame_equal(out.iloc[:3], features(events.iloc[:3]))


def test_reject_labels_and_invalid_data():
    with pytest.raises(ValueError):
        features(development(sample()))
    for invalid in [
        sample().drop(columns="Amount"),
        sample().assign(TransactionId=1),
        sample().assign(FraudResult=2),
        sample().assign(Amount=float("inf")),
    ]:
        with pytest.raises(ValueError):
            development(invalid)
