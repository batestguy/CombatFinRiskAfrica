import pandas as pd
import pytest

from scripts.split_feasibility import DAY, mask_history, split


def test_cutoff_excludes_unconfirmed_labels_and_counts_shared_people():
    at = pd.Timestamp("2020-01-10", tz="UTC")
    frame = pd.DataFrame(
        {
            "time": [at - 3 * DAY, at - DAY, at, at + DAY],
            "known": [at - DAY, at, at + DAY, at + 2 * DAY],
            "customer": [1, 2, 1, 3],
            "label": [1, 0, 0, 1],
        }
    )
    assert split(frame, at, at + DAY) == [1, 1, 1, 0, 1, 1, 1, 0, 1, 1]


def test_repayments_at_or_after_application_are_hidden():
    at = pd.Timestamp("2020-01-10")
    applications = pd.DataFrame({"customerid": [1], "time": [at]})
    history = pd.DataFrame(
        {
            "customerid": [1, 1],
            "creationdate": [at - DAY] * 2,
            "closeddate": [at, at - DAY],
            "firstrepaiddate": [at + DAY, at - DAY],
        }
    )
    result, hidden = mask_history(history, applications)
    assert hidden == [1, 1]
    assert pd.isna(result.closeddate.iloc[0])
    assert result.firstrepaiddate.iloc[1] == at - DAY
    with pytest.raises(pd.errors.MergeError):
        mask_history(history, pd.concat([applications, applications]))
    history.loc[0, "creationdate"] = at
    with pytest.raises(ValueError, match="non-prior"):
        mask_history(history, applications)
