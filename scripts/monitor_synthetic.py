"""Rehearse monitoring on paired fictional weeks without reading any archives."""
import json
import os
from pathlib import Path

import pandas as pd

from .check_synthetic_training import CUTOFF, START, fixture
from .xente_policy import models, separate
from .xente_ranking import select

WEEK = pd.Timedelta(days=7)
DELAY = pd.Timedelta(days=2)
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "synthetic_monitoring"


def payments():
    frame = fixture()
    later = frame.loc[frame.TransactionStartTime >= START].copy()
    later.TransactionStartTime += WEEK
    later.TransactionId += "-later"
    later.BatchId += len(later) // 4
    later.Amount *= 2
    later.FraudResult = later.Amount.gt(7500).astype(int)
    return pd.concat([frame, later], ignore_index=True)


def score(frame, model=None):
    data, features, labels = separate(frame)
    times = data.TransactionStartTime
    if model is None:
        train = times < CUTOFF
        model = models()["logistic"].fit(features.loc[train], labels.loc[train])
    batch = data.loc[times >= START].copy()
    batch["model"] = model.predict_proba(features.loc[batch.index])[:, 1]
    batch["time"] = batch.TransactionStartTime
    batch["day"] = batch.time.dt.normalize()
    batch["tie"] = batch.index
    batch["amount"] = batch.Amount.abs()
    for method in ("model", "amount"):
        selected = select(batch, method, 10, False)
        batch[method + "_review"] = batch.index.isin(selected)
    return batch, labels.loc[batch.index]


def snapshot(batch, labels, start):
    end = start + WEEK
    week = batch.loc[(batch.time >= start) & (batch.time < end)]
    expected = pd.date_range(start, end, freq="15min", inclusive="left")
    if not week.index.is_unique or not week.time.sort_values().reset_index(drop=True).equals(
        pd.Series(expected)
    ):
        raise ValueError("Expected one unique payment every 15 minutes")
    mature = week.loc[week.time + DELAY < end]
    flags = labels.loc[mature.index]
    if not flags.isin([0, 1]).all():
        raise ValueError("Missing or invalid mature outcomes")
    result = dict(as_of_utc=end.isoformat(), payments=len(week), pending=len(week)-len(mature),
                  mature=len(mature), median_ugx=float(week.amount.median()),
                  flags=int(flags.sum()), flagged_customers=int(
                      mature.loc[flags.eq(1), "CustomerId"].nunique()))
    for method in ("model", "amount"):
        reviewed = mature[method + "_review"]
        hits = int(flags.loc[reviewed].sum())
        count = int(reviewed.sum())
        result[method] = dict(reviewed=int(week[method + "_review"].sum()),
                              mature_reviews=count, hits=hits,
                              precision=hits / count if count else None,
                              recall=hits / result["flags"] if result["flags"] else None)
    return result


def rehearse(output=None, model=None):
    os.environ["DO_NOT_TRACK"] = "1"
    from evidently import Report
    from evidently.metrics import ValueDrift

    batch, labels = score(payments(), model)
    weeks = [snapshot(batch, labels, start) for start in (START, START + WEEK)]
    inputs = batch[["amount", "model"]].reset_index(drop=True)
    report = Report([ValueDrift(column=col, method="wasserstein", threshold=0.1)
                     for col in inputs.columns])
    result = report.run(reference_data=inputs.iloc[:672], current_data=inputs.iloc[672:],
                        name="Fictional payments | Jan 9–15 vs Jan 16–22, 2019 UTC")
    metrics = result.dict()["metrics"]
    if not any("column=amount," in m["metric_id"] and m["value"] > 0.1 for m in metrics):
        raise ValueError("Expected the fictional amount shift to be detected")
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
        result.save_html(str(output / "drift.html"))
    summary = dict(scope="Fictional completed-day rankings only. Flags equal amount > 7500 UGX.",
                   weeks=weeks, drift=metrics, seed=42, delay_hours=48, daily_slots=10,
                   training_before_utc=CUTOFF.isoformat(), model="fixed logistic regression")
    return summary


def main():
    raw = json.dumps(rehearse(OUTPUT), indent=2, allow_nan=False)
    (OUTPUT / "summary.json").write_text(raw, encoding="utf-8")
    print(raw)


if __name__ == "__main__":
    main()
