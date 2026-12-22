import pandas as pd
import pytest

from scripts.xente_links import FIELDS, LINKS, development_links, prior_others


def sample():
    return pd.DataFrame([
        ("2019-01-01T00:00:00Z", "a", "A", "X", "S"),
        ("2019-01-01T00:00:00Z", "b", "B", "X", "S"),
        ("2019-01-01T00:01:00Z", "c", "A", "X", "S"),
        ("2019-01-01T00:02:00Z", "d", "C", "Y", "S"),
        ("2019-01-01T00:03:00Z", "e", "D", "X", "S"),
        ("2019-01-23T00:00:00Z", "f", "E", "X", "S"),
    ], columns=FIELDS)


@pytest.mark.parametrize("link,expected", [
    (LINKS[0], [0, 0, 1, 0, 2]),
    (LINKS[1], [0, 0, 1, 2, 3]),
])
def test_strict_history(link, expected):
    raw = sample()
    events = development_links(raw.iloc[::-1])
    assert prior_others(events, link).sort_index().tolist() == expected
    for end in range(1, 6):
        prefix = development_links(raw.iloc[:end])
        assert prior_others(prefix, link).tolist() == expected[:end]


def test_invalid_link_inputs():
    raw = sample()
    for invalid in [raw.assign(FraudResult=0), raw.drop(columns="SubscriptionId"),
                    raw.assign(AccountId=None), raw.assign(CustomerId=" "),
                    raw.assign(TransactionId="duplicate"),
                    raw.assign(TransactionStartTime="2019-01-01")]:
        with pytest.raises(ValueError):
            development_links(invalid)
