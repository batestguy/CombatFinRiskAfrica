"""Fast synthetic unit tests for scripts/credit_benchmark.py (no download needed)."""

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("lightgbm")

from scripts.credit_benchmark import (
    build_features,
    chronological_split,
    decile_table,
    expected_calibration_error,
    ks_statistic,
    parse_issue_dates,
)


def _synthetic_frame(rows_per_year: int = 80) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    records = []
    for year in (2013, 2014, 2015, 2016, 2017):
        for i in range(rows_per_year):
            fico = float(rng.integers(580, 820))
            rev = float(rng.integers(20_000, 150_000))
            amt = float(rng.integers(2_000, 35_000))
            dti = float(rng.uniform(2.0, 38.0))
            prob = 1.0 / (1.0 + np.exp((fico - 680) / 35.0 - 0.04 * (dti - 18)))
            records.append(
                {
                    "issue_d": f"Jun-{year}",
                    "Default": int(rng.random() < prob),
                    "revenue": rev,
                    "dti_n": dti,
                    "loan_amnt": amt,
                    "fico_n": fico,
                    "experience_c": float(rng.integers(0, 2)),
                    "emp_length": "5 years",
                    "purpose": "debt_consolidation" if i % 2 == 0 else "credit_card",
                    "home_ownership_n": "RENT" if i % 3 == 0 else "MORTGAGE",
                }
            )
    return pd.DataFrame(records)


def test_chronological_split_has_zero_overlap():
    df = _synthetic_frame()
    train, cal, test = chronological_split(df, train_end_year=2014, cal_year=2015)
    assert parse_issue_dates(train["issue_d"]).dt.year.max() == 2014
    assert set(parse_issue_dates(cal["issue_d"]).dt.year.unique()) == {2015}
    assert parse_issue_dates(test["issue_d"]).dt.year.min() == 2016
    assert len(train) + len(cal) + len(test) == len(df)


def test_feature_builder_and_bad_dates():
    df = _synthetic_frame(20)
    feats = build_features(df)
    assert {"log_revenue", "log_loan_amnt", "loan_to_income"}.issubset(feats.columns)
    assert "Default" not in feats.columns

    bad = df.copy()
    bad.loc[0, "issue_d"] = "not-a-date"
    with pytest.raises(ValueError, match="unparseable"):
        chronological_split(bad)


def test_metric_helpers():
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1, 0, 1] * 5)
    p = np.where(y == 1, 0.8, 0.2)
    assert ks_statistic(y, p) == pytest.approx(1.0)
    assert expected_calibration_error(y, p, 10) == pytest.approx(0.2)
    deciles = decile_table(y, p)
    assert len(deciles) >= 2
    assert sum(row["count"] for row in deciles) == len(y)
