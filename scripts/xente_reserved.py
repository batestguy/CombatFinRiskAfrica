"""Offline reserved evaluation. Never open the private archive by default."""
import argparse
import hashlib
import os
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from .xente_quality import FIELDS, INPUTS, ROOT, features
from .xente_ranking import SEED, eligible, paired, select

START = pd.Timestamp("2019-02-06", tz="UTC")
END = START + pd.Timedelta(days=7)
DAYS = pd.date_range(START, periods=7)
DELAYS = (7, 1, 14)
CAPS = (10, 5, 20)
DIGEST = "76f6542a2b6b4a5cd70bd84c1ab3335da6040a67e86e6abff6de74e12e8aafb4"


def classifier():
    from lightgbm import LGBMClassifier

    return LGBMClassifier(
        n_estimators=100, learning_rate=0.05, num_leaves=7, min_child_samples=100,
        random_state=SEED, n_jobs=1, deterministic=True, force_col_wise=True, verbosity=-1,
    )


def labels(raw):
    if raw.isna().any() or not raw.isin(["0", "1", 0, 1]).all():
        raise ValueError("Invalid outcome")
    return raw.astype(int)


def split(raw, expected):
    if len(raw.columns) != len(FIELDS) or set(raw.columns) != set(FIELDS):
        raise ValueError("Unexpected schema")
    outcomes = raw.FraudResult
    data = raw.drop(columns="FraudResult")
    stamp = data.TransactionStartTime
    time = pd.to_datetime(stamp, utc=True, errors="coerce")
    if time.isna().any() or not stamp.str.endswith("Z").all():
        raise ValueError("Invalid event time")
    data = data.assign(TransactionStartTime=time).loc[time < END]
    if data.isna().any().any() or not data.TransactionId.is_unique:
        raise ValueError("Missing field or duplicate payment")
    if (not data.CountryCode.eq(256).all() or not data.CurrencyCode.eq("UGX").all()
            or data.Value.lt(0).any() or not np.isfinite(data.Value).all()):
        raise ValueError("Invalid country, currency or value")
    future = data.TransactionStartTime >= START
    if future.sum() != expected or not raw.index.is_unique:
        raise ValueError("Unexpected payment count or row keys")
    target = outcomes.loc[data.index].set_axis(data.TransactionId)
    return data[INPUTS], target.iloc[~future.to_numpy()], target.iloc[future.to_numpy()]


def lock_queues(events, history, factory):
    x = features(events)
    data = events.set_index("TransactionId")
    time = data.TransactionStartTime
    week = time >= START
    if not history.index.equals(time.index[~week]) or (time >= END).any():
        raise ValueError("Invalid training boundary")
    frame = pd.DataFrame(dict(time=time[week], customer=data.CustomerId[week],
                              amount=data.Amount[week].abs()))
    frame["day"] = frame.time.dt.normalize()
    frame["seen"] = frame.customer.isin(data.CustomerId[~week])
    frame["tie"] = pd.util.hash_pandas_object(frame.index).to_numpy()
    x["amount_abs"] = np.log1p(x.amount_abs)
    queues = {}
    for lag in DELAYS:
        train = eligible(time, START, lag)
        y = labels(history.loc[x.index[train]])
        if y.nunique() != 2:
            raise ValueError("Training requires both classes")
        model = factory()
        model.fit(x.loc[train], y)
        frame["tree"] = model.predict_proba(x.loc[week])[:, 1]
        if not np.isfinite(frame.tree).all():
            raise ValueError("Invalid scores")
        for cap in CAPS:
            for method in ("tree", "amount"):
                queues[lag, cap, method] = tuple(select(frame, method, cap, False))
    return frame[["customer", "day", "seen"]], queues


def ratio(a, b):
    return a / b if b else np.nan


def summarize(group):
    flagged = group.flag.eq(1)
    n = int(flagged.sum())
    row = dict(payments=len(group), flags=n, affected=group.customer[flagged].nunique())
    for method, other in (("tree", "amount"), ("amount", "tree")):
        chosen = group[method]
        reviews = int(chosen.sum())
        hits = int((chosen & flagged).sum())
        gains = int((chosen & flagged & ~group[other]).sum())
        losses = int((~chosen & flagged & group[other]).sum())
        stats = dict(reviews=reviews, hits=hits, missed=n-hits, false_alerts=reviews-hits,
                     precision=ratio(hits, reviews), recall=ratio(hits, n),
                     gained=gains, lost=losses, reached=group.customer[chosen & flagged].nunique())
        row.update({f"{method}_{key}": value for key, value in stats.items()})
    row["difference"] = ratio(row["tree_hits"] - row["amount_hits"], n)
    return row


def evaluate(raw, expected=(8697, 25, 7), factory=classifier):
    events, history, held = split(raw, expected[0])
    frame, queues = lock_queues(events, history, factory)
    frame["flag"] = labels(held)
    counts = frame.loc[frame.flag.eq(1), "customer"].value_counts()
    if (counts.sum(), len(counts)) != expected[1:]:
        raise ValueError("Unexpected outcome totals")
    rows = []
    for lag in DELAYS:
        for cap in CAPS:
            batch = frame.assign(**{
                name: frame.index.isin(queues[lag, cap, name]) for name in ("tree", "amount")
            })
            overall = summarize(batch)
            if len(counts):
                _, _, low, high = paired(batch.assign(alert=batch.tree), batch.amount)
                overall.update(low=low, high=high, largest_share=counts.iloc[0]/counts.sum())
            base = dict(delay=lag, capacity=cap)
            rows.append(dict(**base, subset="all", **overall))
            groups = [("returning", batch.seen), ("new", ~batch.seen)]
            groups.extend((day.date().isoformat(), batch.day.eq(day)) for day in DAYS)
            for rank, customer in enumerate(counts.index, 1):
                groups.append((f"omit_rank_{rank}", batch.customer.ne(customer)))
            for name, mask in groups:
                rows.append(dict(**base, subset=name, **summarize(batch.loc[mask])))
    return pd.DataFrame(rows)


def publish(results, output):
    """Expose a complete report only if the destination is still absent."""
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        staging = Path(work) / output.name
        with staging.open("x", encoding="utf-8", newline="") as stream:
            results.to_csv(stream, index=False, na_rep="NA")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(staging, output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-reserved", action="store_true", required=True)
    parser.parse_args()
    if sys.version_info[:2] != (3, 12):
        raise RuntimeError("Use the Python 3.12 ranking environment")
    for line in (ROOT / "requirements-ranking.txt").read_text().splitlines():
        package, pin = line.split("==")
        if version(package) != pin:
            raise RuntimeError("Ranking environment mismatch")
    output = ROOT / "reports" / "xente_reserved.csv"
    if output.exists():
        raise FileExistsError("Preserve the original result")
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with path.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != DIGEST:
            raise ValueError("Archive fingerprint mismatch")
        source.seek(0)
        with ZipFile(source) as archive, archive.open("training.csv") as stream:
            raw = pd.read_csv(stream, dtype={"FraudResult": "string"})
    publish(evaluate(raw), output)


if __name__ == "__main__":
    main()
