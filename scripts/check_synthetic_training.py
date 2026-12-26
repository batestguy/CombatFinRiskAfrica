"""Exercise development feature and training code using only fictional payments."""
from datetime import date
from importlib.metadata import version
from pathlib import Path
import platform

import numpy as np
import pandas as pd

from .xente_policy import models, score_week, separate

SEED = 42
DAY = date(2019, 1, 9)
START = pd.Timestamp(DAY, tz="UTC")
CUTOFF = START - pd.Timedelta(days=7)
SCORES = ["logistic", "tree"]


def fixture():
    rng = np.random.default_rng(SEED)
    times = pd.date_range(START - pd.Timedelta(days=21), periods=28 * 96, freq="15min")
    amounts = rng.integers(1, 10001, len(times))
    return pd.DataFrame({
        "TransactionId": [f"fiction-{i}" for i in range(len(times))],
        "BatchId": np.arange(len(times)) // 4,
        "CustomerId": rng.integers(0, 16, len(times)),
        "TransactionStartTime": times,
        "Amount": amounts,
        "FraudResult": (amounts > 7500).astype(int),
    })


def evaluate(frame, factory=models):
    data, x, labels = separate(frame)
    times = data.TransactionStartTime
    train = times < CUTOFF
    if train.sum() != 1344 or times.eq(CUTOFF).sum() != 1:
        raise ValueError("Unexpected training boundary")
    ledger = []
    scores = score_week(data, x, labels.loc[train], DAY, 7, ledger, factory)
    if len(ledger) != 2 or any(row["eligible"] != 1344 or row["immature"] != 672
                               or row["scored"] != 672 for row in ledger):
        raise ValueError("Unexpected training or evaluation counts")
    if not scores.index.equals(data.index[times >= START]):
        raise ValueError("Missing or misaligned weekly predictions")
    if any(scores[name].nunique() < 2 for name in SCORES):
        raise ValueError("Expected nonconstant predictions")
    return x, scores[SCORES]


def main(fitted=None, factory=models):
    pins = Path(__file__).resolve().parents[1] / "requirements-ranking.txt"
    for line in pins.read_text().splitlines():
        name, expected = line.split("==")
        if version(name) != expected:
            raise RuntimeError(f"Expected {name} {expected}")
    frame = fixture()
    x, scores = evaluate(frame, factory if fitted is None else lambda: fitted)
    times = frame.TransactionStartTime
    if x.shape != (2688, 6):
        raise ValueError("Unexpected feature dimensions")
    for hours in (1, 24):
        expected = sum(frame.CustomerId.eq(frame.CustomerId.shift(step)).astype(int)
                       for step in range(1, hours * 4 + 1))
        np.testing.assert_array_equal(x[f"prior_{hours}h"], expected)
    np.testing.assert_allclose(x.amount_abs, np.log1p(frame.Amount.abs()))
    np.testing.assert_array_equal(x.is_credit, frame.Amount.lt(0))
    np.testing.assert_array_equal(x.hour_utc, times.dt.hour)
    np.testing.assert_array_equal(x.weekday_utc, times.dt.weekday)
    first = frame.CustomerId.iloc[0]
    frame.loc[times >= CUTOFF, "FraudResult"] ^= 1
    relabelled, rescored = evaluate(frame, factory)
    pd.testing.assert_frame_equal(x, relabelled, check_exact=True)
    pd.testing.assert_frame_equal(scores, rescored, check_exact=True)
    changed = times >= START + pd.Timedelta(days=6)
    frame.loc[changed, "Amount"] = -50000
    frame.loc[changed, "CustomerId"] = first
    updated, rerun = evaluate(frame, factory)
    earlier = frame.loc[~changed, "TransactionId"]
    pd.testing.assert_frame_equal(x.loc[earlier], updated.loc[earlier], check_exact=True)
    pd.testing.assert_frame_equal(scores.iloc[:-96], rerun.iloc[:-96], check_exact=True)
    if scores.iloc[-96:].equals(rerun.iloc[-96:]):
        raise ValueError("Final-day perturbation had no effect")
    return dict(payments=len(x), features=x.shape[1], training=int((times < CUTOFF).sum()),
                immature=int(((times >= CUTOFF) & (times < START)).sum()),
                scored_per_model=len(scores), unchanged_before_final_day=len(scores) - 96,
                withheld_labels_check_passed=1, future_inputs_check_passed=1)


if __name__ == "__main__":
    results = main()
    print(f"Fictional payments only | Python {platform.python_version()} | seed {SEED}")
    print(results)
