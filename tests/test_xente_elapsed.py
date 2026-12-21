import pandas as pd
import pytest

from scripts.xente_elapsed import COLUMNS, elapsed
from scripts.xente_quality import END


def test_prior_distinct_instant_and_missing_history():
    times = [END + pd.Timedelta(seconds=s) for s in (-61, -61, -5, -1, -1, 3)]
    events = pd.DataFrame(dict(zip(COLUMNS, [range(6), [1, 1, 2, 1, 1, 1], times])))
    out = elapsed(events)
    assert out.no_history.tolist() == [True, True, True, False, False, False]
    assert out.elapsed_seconds.iloc[:3].isna().all()
    assert out.elapsed_seconds.iloc[3:].tolist() == [60, 60, 4]
    pd.testing.assert_frame_equal(out, elapsed(events.iloc[::-1]).sort_index())
    for size in (1, 4, 5):
        pd.testing.assert_frame_equal(out.iloc[:size], elapsed(events.iloc[:size]))
    for bad in (events.assign(TransactionId=1), events.assign(CustomerId=None),
                events.assign(FraudResult=0), events.assign(TransactionStartTime=1)):
        with pytest.raises(ValueError):
            elapsed(bad)
