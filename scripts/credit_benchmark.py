"""Reproducible international credit scoring benchmark (Lending Club, CC BY 4.0).

Source: Zenodo DOI 10.5281/zenodo.11295916 (US peer-to-peer loans, 2007-2018).
Strictly separate from SuperLender (Nigeria inferred, ON HOLD) and Xente (Uganda).
Run with Python 3.12 (scikit-learn 1.9.0, lightgbm 4.7.0, pandas 2.2.3):
    C:\\Users\\TOSHIBA\\ds-general\\python.exe scripts/credit_benchmark.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = (
    ROOT / "data/private/credit_benchmark/LC_loans_granting_model_dataset.csv"
)
OUT_JSON = ROOT / "data/private/credit_benchmark/benchmark_summary.json"

NUMERIC_RAW = ["revenue", "dti_n", "loan_amnt", "fico_n", "experience_c"]
NUMERIC_DERIVED = ["log_revenue", "log_loan_amnt", "loan_to_income"]
NUMERIC_FEATURES = NUMERIC_RAW + NUMERIC_DERIVED
CATEGORICAL_FEATURES = ["emp_length", "purpose", "home_ownership_n"]
TARGET_COL = "Default"
DATE_COL = "issue_d"
REQUIRED_COLS = [DATE_COL, TARGET_COL, *NUMERIC_RAW, *CATEGORICAL_FEATURES]

EMP_ORDER = {
    "< 1 year": 0,
    "1 year": 1,
    "2 years": 2,
    "3 years": 3,
    "4 years": 4,
    "5 years": 5,
    "6 years": 6,
    "7 years": 7,
    "8 years": 8,
    "9 years": 9,
    "10+ years": 10,
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_issue_dates(raw: pd.Series) -> pd.Series:
    parsed = pd.to_datetime(raw, format="%b-%Y", errors="coerce")
    if parsed.isna().any():
        bad = int(parsed.isna().sum())
        raise ValueError(f"Found {bad} unparseable {DATE_COL} values")
    return parsed


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Build strictly application-time features without inspecting targets."""
    missing = [c for c in REQUIRED_COLS if c not in frame.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    out = frame[[*NUMERIC_RAW, *CATEGORICAL_FEATURES]].copy()
    for col in NUMERIC_RAW:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    rev_clip = out["revenue"].clip(lower=0)
    amt_clip = out["loan_amnt"].clip(lower=0)
    out["log_revenue"] = np.log1p(rev_clip)
    out["log_loan_amnt"] = np.log1p(amt_clip)
    out["loan_to_income"] = np.where(
        rev_clip > 0, (amt_clip / rev_clip).clip(upper=20.0), np.nan
    )
    for col in CATEGORICAL_FEATURES:
        out[col] = out[col].fillna("MISSING").astype(str).str.strip()
        out.loc[out[col] == "", col] = "MISSING"
    return out


def chronological_split(
    frame: pd.DataFrame,
    train_end_year: int = 2014,
    cal_year: int = 2015,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split strictly by issue year: train <= 2014, cal == 2015, test > 2015."""
    dates = parse_issue_dates(frame[DATE_COL])
    years = dates.dt.year
    train = frame.loc[years <= train_end_year].copy()
    cal = frame.loc[years == cal_year].copy()
    test = frame.loc[years > cal_year].copy()
    if train.empty or cal.empty or test.empty:
        raise ValueError("Chronological split produced an empty partition")
    return train, cal, test


def ks_statistic(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    fpr, tpr, _ = roc_curve(y_true, y_prob)
    return float(np.max(np.abs(tpr - fpr)))


def expected_calibration_error(
    y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10
) -> float:
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        low, high = edges[i], edges[i + 1]
        if i == n_bins - 1:
            mask = (y_prob >= low) & (y_prob <= high)
        else:
            mask = (y_prob >= low) & (y_prob < high)
        count = int(mask.sum())
        if count == 0:
            continue
        ece += (count / n) * abs(float(y_true[mask].mean() - y_prob[mask].mean()))
    return float(ece)


def decile_table(y_true: np.ndarray, y_prob: np.ndarray) -> list[dict[str, Any]]:
    df = pd.DataFrame({"y": y_true, "p": y_prob})
    df["decile"] = pd.qcut(df["p"], q=10, labels=False, duplicates="drop") + 1
    overall = float(df["y"].mean())
    rows: list[dict[str, Any]] = []
    for dec, grp in df.groupby("decile", sort=True):
        rate = float(grp["y"].mean())
        rows.append(
            {
                "decile": int(dec),
                "count": int(len(grp)),
                "defaults": int(grp["y"].sum()),
                "default_rate": round(rate, 5),
                "mean_predicted": round(float(grp["p"].mean()), 5),
                "lift_vs_overall": round(rate / overall, 4) if overall > 0 else 0.0,
            }
        )
    return rows


def bootstrap_auc_ci(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    draws: int = 500,
    seed: int = 42,
    max_sample: int = 50_000,
) -> tuple[float, float, int]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    if n > max_sample:
        idx_sub = rng.choice(n, size=max_sample, replace=False)
        y_s, p_s = y_true[idx_sub], y_prob[idx_sub]
    else:
        y_s, p_s = y_true, y_prob
    m = len(y_s)
    aucs: list[float] = []
    for _ in range(draws):
        sample = rng.integers(0, m, size=m)
        ys = y_s[sample]
        if ys.min() == ys.max():
            continue
        aucs.append(float(roc_auc_score(ys, p_s[sample])))
    lo, hi = np.percentile(aucs, [2.5, 97.5])
    return float(lo), float(hi), m


def fit_platt_calibrator(cal_probs: np.ndarray, cal_y: np.ndarray) -> LogisticRegression:
    clipped = np.clip(cal_probs, 1e-6, 1 - 1e-6)
    logits = np.log(clipped / (1 - clipped)).reshape(-1, 1)
    calibrator = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
    calibrator.fit(logits, cal_y)
    return calibrator


def apply_platt(calibrator: LogisticRegression, probs: np.ndarray) -> np.ndarray:
    clipped = np.clip(probs, 1e-6, 1 - 1e-6)
    logits = np.log(clipped / (1 - clipped)).reshape(-1, 1)
    return calibrator.predict_proba(logits)[:, 1]


def evaluate_predictions(
    y_true: np.ndarray,
    raw_prob: np.ndarray,
    cal_prob: np.ndarray | None = None,
    with_ci: bool = False,
) -> dict[str, Any]:
    prob = cal_prob if cal_prob is not None else raw_prob
    metrics: dict[str, Any] = {
        "count": int(len(y_true)),
        "defaults": int(y_true.sum()),
        "default_rate": round(float(y_true.mean()), 5),
        "roc_auc": round(float(roc_auc_score(y_true, prob)), 5),
        "pr_auc": round(float(average_precision_score(y_true, prob)), 5),
        "ks": round(ks_statistic(y_true, prob), 5),
        "brier_raw": round(float(brier_score_loss(y_true, raw_prob)), 5),
        "brier_calibrated": round(float(brier_score_loss(y_true, prob)), 5),
        "ece_10bin": round(expected_calibration_error(y_true, prob, 10), 5),
    }
    if with_ci:
        lo, hi, n_used = bootstrap_auc_ci(y_true, prob)
        metrics["roc_auc_95ci"] = [round(lo, 5), round(hi, 5)]
        metrics["ci_sample_size"] = n_used
    return metrics


def subgroup_metrics(
    frame: pd.DataFrame,
    y_true: np.ndarray,
    probs: np.ndarray,
    column: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    top_vals = frame[column].value_counts().head(top_k).index.tolist()
    rows: list[dict[str, Any]] = []
    for val in top_vals:
        mask = (frame[column] == val).to_numpy()
        yv = y_true[mask]
        pv = probs[mask]
        if len(yv) < 50 or yv.min() == yv.max():
            continue
        rows.append(
            {
                "group": str(val),
                "count": int(len(yv)),
                "defaults": int(yv.sum()),
                "default_rate": round(float(yv.mean()), 5),
                "mean_predicted": round(float(pv.mean()), 5),
                "roc_auc": round(float(roc_auc_score(yv, pv)), 5),
            }
        )
    return rows


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                NUMERIC_FEATURES,
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=True),
                CATEGORICAL_FEATURES,
            ),
        ]
    )


def run_benchmark(
    frame: pd.DataFrame,
    source_meta: dict[str, Any],
    lgb_estimators: int = 200,
) -> dict[str, Any]:
    dates = parse_issue_dates(frame[DATE_COL])
    frame = frame.copy()
    frame["_year"] = dates.dt.year
    frame[TARGET_COL] = pd.to_numeric(frame[TARGET_COL], errors="raise").astype(int)
    if not set(frame[TARGET_COL].unique()).issubset({0, 1}):
        raise ValueError("Target Default must be binary 0/1")

    train_df, cal_df, test_df = chronological_split(frame)
    x_train = build_features(train_df)
    y_train = train_df[TARGET_COL].to_numpy()
    x_cal = build_features(cal_df)
    y_cal = cal_df[TARGET_COL].to_numpy()
    x_test = build_features(test_df)
    y_test = test_df[TARGET_COL].to_numpy()

    # Year-by-year distribution table to quantify right-censoring / maturity drift.
    by_year = []
    for yr, grp in frame.groupby("_year", sort=True):
        by_year.append(
            {
                "year": int(yr),
                "count": int(len(grp)),
                "defaults": int(grp[TARGET_COL].sum()),
                "default_rate": round(float(grp[TARGET_COL].mean()), 5),
            }
        )

    # 1. Logistic Regression baseline (all preprocessing fitted on Train ONLY).
    logreg = Pipeline(
        [
            ("prep", build_preprocessor()),
            ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=42)),
        ]
    )
    logreg.fit(x_train, y_train)
    lr_cal_raw = logreg.predict_proba(x_cal)[:, 1]
    lr_test_raw = logreg.predict_proba(x_test)[:, 1]
    lr_platt = fit_platt_calibrator(lr_cal_raw, y_cal)
    lr_test_cal = apply_platt(lr_platt, lr_test_raw)

    # 2. LightGBM challenger (categoricals converted using train-derived categories).
    prep_lgb = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=True), CATEGORICAL_FEATURES),
        ]
    )
    x_train_m = prep_lgb.fit_transform(x_train)
    x_cal_m = prep_lgb.transform(x_cal)
    x_test_m = prep_lgb.transform(x_test)

    gbm = lgb.LGBMClassifier(
        n_estimators=lgb_estimators,
        num_leaves=31,
        learning_rate=0.05,
        min_child_samples=200,
        subsample_for_bin=200_000,
        random_state=42,
        n_jobs=4,
        verbose=-1,
    )
    gbm.fit(x_train_m, y_train)
    gbm_cal_raw = gbm.predict_proba(x_cal_m)[:, 1]
    gbm_test_raw = gbm.predict_proba(x_test_m)[:, 1]
    gbm_platt = fit_platt_calibrator(gbm_cal_raw, y_cal)
    gbm_test_cal = apply_platt(gbm_platt, gbm_test_raw)

    # Year-by-year out-of-time breakdown (2016, 2017, 2018).
    test_years = test_df["_year"].to_numpy()
    by_test_year: list[dict[str, Any]] = []
    for yr in sorted(np.unique(test_years)):
        mask = test_years == yr
        by_test_year.append(
            {
                "year": int(yr),
                "logistic": evaluate_predictions(y_test[mask], lr_test_raw[mask], lr_test_cal[mask]),
                "lightgbm": evaluate_predictions(y_test[mask], gbm_test_raw[mask], gbm_test_cal[mask]),
            }
        )

    return {
        "source": source_meta,
        "split": {
            "train_years": "<= 2014",
            "calibration_year": "2015",
            "test_years": "2016-2018",
            "train_rows": int(len(train_df)),
            "cal_rows": int(len(cal_df)),
            "test_rows": int(len(test_df)),
        },
        "by_year": by_year,
        "models": {
            "logistic_regression": {
                "calibration_2015": evaluate_predictions(y_cal, lr_cal_raw),
                "test_2016_2018": evaluate_predictions(y_test, lr_test_raw, lr_test_cal, with_ci=True),
                "deciles_test": decile_table(y_test, lr_test_cal),
                "subgroups_home_ownership": subgroup_metrics(x_test, y_test, lr_test_cal, "home_ownership_n", 4),
                "subgroups_purpose": subgroup_metrics(x_test, y_test, lr_test_cal, "purpose", 5),
            },
            "lightgbm": {
                "calibration_2015": evaluate_predictions(y_cal, gbm_cal_raw),
                "test_2016_2018": evaluate_predictions(y_test, gbm_test_raw, gbm_test_cal, with_ci=True),
                "deciles_test": decile_table(y_test, gbm_test_cal),
                "subgroups_home_ownership": subgroup_metrics(x_test, y_test, gbm_test_cal, "home_ownership_n", 4),
                "subgroups_purpose": subgroup_metrics(x_test, y_test, gbm_test_cal, "purpose", 5),
            },
        },
        "test_by_year": by_test_year,
    }


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Benchmark dataset not found at {DATA_PATH}")
    digest = sha256_file(DATA_PATH)
    df = pd.read_csv(DATA_PATH, usecols=REQUIRED_COLS, low_memory=False)
    meta = {
        "title": "Lending Club loan dataset for granting models",
        "doi": "10.5281/zenodo.11295916",
        "license": "CC BY 4.0",
        "geography": "United States (international benchmark only)",
        "access_date": "2026-12-29",
        "file": DATA_PATH.name,
        "sha256": digest,
        "rows_total": int(len(df)),
    }
    summary = run_benchmark(df, meta)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Wrote", OUT_JSON)
    print(json.dumps({
        "split": summary["split"],
        "logistic_test": summary["models"]["logistic_regression"]["test_2016_2018"],
        "lightgbm_test": summary["models"]["lightgbm"]["test_2016_2018"],
    }, indent=2))


if __name__ == "__main__":
    main()
