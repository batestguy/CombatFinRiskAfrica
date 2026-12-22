"""Development-only policy evaluation. Run as a module with --development."""
import argparse
from collections import defaultdict
from datetime import date
from hashlib import sha256
from importlib.metadata import version
from itertools import product
import json
import platform
import subprocess
from tempfile import TemporaryDirectory
import warnings
from zipfile import ZipFile

import numpy as np
import pandas as pd

from .audit_integrity import XENTE
from .check_policy_design import (CAPS, COSTS, METHODS, UNITS, LAGS, TESTS, TEST_COUNTS, PRIMARY, protocol_digest,
                                  selection_starts, verify)
from .policy_queue import ADMIT, SCORES, lock, tune
from .xente_quality import ROOT, INPUTS, development, features
from .xente_ranking import eligible


def start_utc(day):
    return pd.Timestamp(day, tz="UTC")


def load_inputs():
    (archive,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    if sha256(archive.read_bytes()).hexdigest() != XENTE:
        raise ValueError("Source fingerprint mismatch")
    with ZipFile(archive) as source, source.open("training.csv") as stream:
        frame = development(pd.read_csv(stream))
    if len(frame) != 68602:
        raise ValueError("Development cohort changed")
    return separate(frame)


def separate(frame):
    if frame.TransactionStartTime.max() >= start_utc(date(2019, 1, 23)):
        raise ValueError("Outside development period")
    data = frame.set_index("TransactionId")
    labels = data.pop("FraudResult")
    x = features(frame[INPUTS])
    x["amount_abs"] = np.log1p(x.amount_abs)
    if not x.index.equals(labels.index) or not labels.isin([0, 1]).all():
        raise ValueError("Label alignment")
    return data, x, labels


def models():
    from lightgbm import LGBMClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return dict(logistic=make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
                tree=LGBMClassifier(n_estimators=100, learning_rate=.05, num_leaves=7,
                                    min_child_samples=100, random_state=42, n_jobs=1,
                                    deterministic=True, force_col_wise=True, verbosity=-1))


def week_index(data, day):
    t = data.TransactionStartTime
    start = start_utc(day)
    keys = data.index[(t >= start) & (t < start + pd.Timedelta(days=7))]
    if t.loc[keys].dt.normalize().nunique() != 7:
        raise ValueError("Missing calendar day")
    return keys


def score_week(data, x, training_y, day, lag, ledger, factory=models):
    time = data.TransactionStartTime
    start = start_utc(day)
    training = data.index[eligible(time, start, lag)]
    if not training.equals(training_y.index) or not x.index.equals(data.index):
        raise ValueError("Training boundary mismatch")
    if set(training_y.unique()) != {0, 1}:
        raise ValueError("Unsupported training classes")
    keys = week_index(data, day)
    active = data.loc[keys]
    history = data.CustomerId.loc[training]
    frame = pd.DataFrame(dict(time=time.loc[keys], customer=active.CustomerId,
                              batch=active.BatchId, week=day.isoformat(),
                              seen=active.CustomerId.isin(data.CustomerId[time < start]),
                              trained=active.CustomerId.isin(history),
                              prior=x.prior_24h.loc[keys], activity=x.prior_1h.loc[keys],
                              amount=active.Amount.abs()))
    for name, model in factory().items():
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            model.fit(x.loc[training], training_y)
            score = model.predict_proba(x.loc[keys])[:, 1]
        if not np.isfinite(score).all() or ((score < 0) | (score > 1)).any():
            raise ValueError("Invalid model score")
        frame[name] = score
        ledger.append(dict(start=day.isoformat(), lag=lag, method=name,
                           before=(start-pd.Timedelta(days=lag)).isoformat(),
                           eligible=len(training), immature=int((time < start).sum())-len(training),
                           customers=history.nunique(), positives=int(training_y.sum()),
                           negatives=int(training_y.eq(0).sum()),
                           affected=history[training_y.eq(1)].nunique(),
                           earliest=time.loc[training].min(), latest=time.loc[training].max(),
                           scored=len(keys), scored_customers=frame.customer.nunique(),
                           overlap=frame.loc[frame.trained, "customer"].nunique(), missing_days=0))
    frame["tie"] = pd.util.hash_pandas_object(frame.index).to_numpy()
    return frame.sort_values(["time", "tie", "TransactionId"])


def support_reason(data, labels, day, lag):
    days = selection_starts(day, lag)
    for origin in (*days, day):
        week_index(data, origin)
        train = eligible(data.TransactionStartTime, start_utc(origin), lag)
        if labels.loc[train].nunique() < 2:
            return f"Training without both classes at {origin}"
    keys = week_index(data, days[0]).append(week_index(data, days[1]))
    if labels.loc[keys].nunique() < 2:
        return "Selection without both classes"
    return ""


def unsupported_rows(context, reason):
    return [dict(**context, cap=cap, ratio=ratio, unit=unit, method=method, unsupported=reason)
            for cap, ratio, unit, method in product(CAPS, COSTS, UNITS, METHODS)]


def evaluate(data, x, labels, factory=models):
    from .policy_metrics import collect, finish, score_metrics
    from .policy_diagnostics import diagnostics

    cache, output, primary, unsupported = {}, defaultdict(list), [], []

    def scored(day, lag):
        if (day, lag) not in cache:
            mask = eligible(data.TransactionStartTime, start_utc(day), lag)
            cache[day, lag] = score_week(data, x, labels.loc[mask], day, lag,
                                         output["fits"], factory)
        return cache[day, lag]

    for day, expected in zip(TESTS, TEST_COUNTS, strict=True):
        for lag in LAGS:
            context = dict(week=day.isoformat(), lag=lag)
            days = selection_starts(day, lag)
            if len(week_index(data, day)) != expected:
                raise ValueError("Test cohort changed")
            pool_keys = week_index(data, days[0]).append(week_index(data, days[1]))
            if data.TransactionStartTime.loc[pool_keys].max()+pd.Timedelta(days=lag) >= start_utc(day):
                raise ValueError("Immature selection labels")
            if len(pool_keys) < 420:
                raise ValueError("Insufficient selection payments")
            pool_y = labels.loc[pool_keys]
            output["pools"].append(dict(**context, first=days[0], second=days[1],
                                        payments=len(pool_y), flags=int(pool_y.sum()),
                                        negatives=int(pool_y.eq(0).sum()),
                                        customers=data.CustomerId.loc[pool_keys].nunique()))
            reason = support_reason(data, labels, day, lag)
            if reason:
                unsupported.extend(unsupported_rows(context, reason))
                continue
            pool = pd.concat([scored(w, lag) for w in days], verify_integrity=True)
            target = labels.loc[pool.index]
            frozen = tune(pool, target, context, output["grid"])
            frame = scored(day, lag)
            if len(frame) != expected:
                raise ValueError("Test cohort changed")
            decisions = lock(frame, frozen)
            # Only now may held outcomes enter reporting.
            test = frame.assign(flag=labels.loc[frame.index])
            if test.flag.isna().any() or not test.index.is_unique:
                raise ValueError("Unaligned test rows")
            score_metrics(test, context, output)
            collect(test, decisions, context, output)
            if lag == PRIMARY[0]:
                hit = {name: decisions[(*PRIMARY[1:], name)][1] == ADMIT for name in ("tree", "amount")}
                primary.append(test.drop(columns=list(SCORES)).assign(**hit))
    output["weekly"].extend(unsupported)
    tables = finish(output)
    for row in output["fits"]:
        block = cache[date.fromisoformat(row["start"]), row["lag"]]
        row["scored_flags"] = int(labels.loc[block.index].sum())
    tables["fits"] = pd.DataFrame(output["fits"])
    if len(primary) != len(TESTS):
        tables["decision"] = pd.DataFrame([dict(outcome="Inconclusive: incomplete primary schedule")])
        return tables
    pooled = pd.concat(primary, verify_integrity=True)
    if len(pooled) != sum(TEST_COUNTS) or pooled.flag.sum() != 29 or pooled.loc[pooled.flag.eq(1), "customer"].nunique() != 17:
        raise ValueError("Outcome reconciliation failed")
    extra = diagnostics(pooled)
    if set(extra) & set(tables):
        raise ValueError("Duplicate table name")
    return tables | extra


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--development", action="store_true", required=True)
    parser.parse_args()
    verify()
    pinned = dict(line.strip().split("==") for line in (ROOT / "requirements-ranking.txt").read_text().splitlines() if line.strip())
    if platform.python_version() != "3.12.13" or any(version(k) != v for k, v in pinned.items()):
        raise RuntimeError("Wrong ranking environment")
    destination = ROOT / "data/private/policy_v1"
    if destination.exists():
        raise FileExistsError("Preserve previous policy output")
    destination.parent.mkdir(parents=True, exist_ok=True)
    files = ["xente_policy", "policy_queue", "policy_metrics", "policy_diagnostics",
             "check_policy_design", "xente_quality", "xente_ranking", "audit_integrity"]
    manifest = dict(protocol=protocol_digest(), archive=XENTE, seed=42, packages=pinned,
                    python=platform.python_version(), revision=subprocess.check_output(
                        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    scripts={f: sha256((ROOT/"scripts"/(f+".py")).read_bytes()).hexdigest() for f in files})
    tables = evaluate(*load_inputs())
    with TemporaryDirectory(dir=destination.parent) as temp:
        from pathlib import Path
        stage = Path(temp) / "policy_v1"
        stage.mkdir()
        for name, table in tables.items():
            if {"customer", "batch", "TransactionId", "CustomerId", "BatchId"} & set(table.columns):
                raise ValueError("Identifier in output")
            table.to_csv(stage / (name+".csv"), index=False, na_rep="NA")
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
        stage.rename(destination)
    print("Aggregate rows", {name: len(t) for name, t in tables.items()})


if __name__ == "__main__":
    main()
