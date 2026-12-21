"""Private Xente development comparison. No fitted objects or identifiers saved."""
from zipfile import ZipFile

import numpy as np
import pandas as pd

if __package__:
    from .xente_quality import ROOT, INPUTS, development, features
else:
    from xente_quality import ROOT, INPUTS, development, features

SEED = 42
WEEKS = pd.date_range("2019-01-02", periods=3, freq="7D", tz="UTC")


def eligible(time, start, lag):
    return time < start - pd.Timedelta(days=lag)


def select(frame, score, cap, unique):
    ranked = frame.sort_values(["day", score, "time", "tie"],
                               ascending=[True, False, True, True])
    if unique:
        ranked = ranked.drop_duplicates(["day", "customer"])
    return ranked.groupby("day").head(cap).index


def evaluate(batch, keys, rows):
    positives = batch[batch.flag == 1]
    found = positives[positives.alert]
    days = batch.groupby(["customer", "day"])[["flag", "alert"]].max()
    rows.append([*keys, len(batch), int(batch.alert.sum()), int(batch.alert.sum()) - len(found),
                 len(positives), len(found), positives.customer.nunique(), found.customer.nunique(),
                 int(days.alert.sum()), int(days.flag.sum()), int(days.loc[days.alert, "flag"].sum())])


def interval(positive, column):
    # Resample whole affected customers with paired selections held fixed.
    groups = positive.groupby("customer")[column].agg(["sum", "size"]).to_numpy()
    sample = np.random.default_rng(SEED).integers(len(groups), size=(5000, len(groups)))
    totals = groups[sample].sum(axis=1)
    return np.percentile(totals[:, 0] / totals[:, 1], [2.5, 97.5])


def paired(batch, reference):
    positive = batch.loc[batch.flag == 1].copy()
    positive["delta"] = positive.alert.astype(int) - reference.loc[positive.index].astype(int)
    return [int(positive.delta.eq(1).sum()), int(positive.delta.eq(-1).sum()),
            *interval(positive, "delta")]


def run():
    from lightgbm import LGBMClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with ZipFile(path) as archive, archive.open("training.csv") as stream:
        data = development(pd.read_csv(stream))
    x = features(data[INPUTS])
    data = data.set_index("TransactionId").loc[x.index]
    time = data.TransactionStartTime
    y = data.FraudResult
    x["amount_abs"] = np.log1p(x.amount_abs)
    weeks = []
    for start in WEEKS:
        mask = (time >= start) & (time < start + pd.Timedelta(days=7))
        week = pd.DataFrame(dict(time=time[mask], customer=data.CustomerId[mask],
                                 flag=y[mask], activity=x.prior_1h[mask],
                                 amount=data.Amount[mask].abs()))
        week["day"] = week.time.dt.normalize()
        week["tie"] = pd.util.hash_pandas_object(week.index).to_numpy()
        week["week"] = start.date().isoformat()
        week["seen"] = week.customer.isin(data.CustomerId[time < start])
        for lag in (1, 7, 14):
            train = eligible(time, start, lag)
            for name, inputs in [("logit", x), ("no_size", x.drop(columns="amount_abs"))]:
                model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
                model.fit(inputs.loc[train], y.loc[train])
                week[f"{name}_{lag}d"] = model.decision_function(inputs.loc[mask])
            tree = LGBMClassifier(n_estimators=100, learning_rate=0.05, num_leaves=7,
                                  min_child_samples=100, random_state=SEED, n_jobs=1,
                                  deterministic=True, force_col_wise=True, verbosity=-1)
            tree.fit(x.loc[train], y.loc[train])
            week[f"tree_{lag}d"] = tree.predict_proba(x.loc[mask])[:, 1]
        weeks.append(week)
    events = pd.concat(weeks, verify_integrity=True)
    if len(events) != 19718 or events.flag.sum() != 29 or events.day.nunique() != 21:
        raise ValueError("Development cohort differs from timing audit")
    rows, bounds = [], []
    top = events[events.flag == 1].customer.value_counts().head(5).index
    for unique in (False, True):
        for cap in (5, 10, 20):
            scores = ["activity", "amount"] + [
                f"{method}_{lag}d" for lag in (1, 7, 14)
                for method in ("logit", "no_size", "tree")]
            selections = {}
            for score in scores:
                alerts = select(events, score, cap, unique)
                batch = events.assign(alert=events.index.isin(alerts))
                selections[score] = batch.alert
                keys = [unique, cap, score]
                evaluate(batch, keys + ["all"], rows)
                for name, subset in batch.groupby("week"):
                    evaluate(subset, keys + [name], rows)
                for name, subset in [("returning", batch[batch.seen]), ("new", batch[~batch.seen]),
                                     ("outside_top5", batch[~batch.customer.isin(top)])]:
                    evaluate(subset, keys + [name], rows)
            for score, selected in selections.items():
                batch = events.assign(alert=selected)
                lag = score.rsplit("_", 1)[-1]
                references = ["activity", "amount"]
                if score in ("activity", "amount"):
                    references.extend(["logit_1d", "logit_7d", "logit_14d"])
                else:
                    references.append(f"logit_{lag}")
                limits = interval(batch[batch.flag == 1], "alert")
                for reference in references:
                    if reference != score:
                        bounds.append([unique, cap, score, reference, *limits,
                                       *paired(batch, selections[reference])])
    names = ["one_per_customer", "daily", "method"]
    results = pd.DataFrame(rows, columns=names + [
        "slice", "payments", "reviews", "false_alerts", "flags", "hits", "affected", "reached",
        "reviewed_customer_days", "flagged_customer_days", "covered_customer_days"])
    results["precision"] = results.hits / results.reviews
    results["recall"] = results.hits / results["flags"]
    results["reviews_per_hit"] = results.reviews / results.hits.replace(0, np.nan)
    folder = ROOT / "reports"
    results.to_csv(folder / "xente_ranking.csv", index=False, na_rep="NA", float_format="%.6f")
    pd.DataFrame(bounds, columns=names + ["reference", "recall_low", "recall_high",
                                         "gained", "lost", "difference_low",
                                         "difference_high"]).to_csv(
        folder / "xente_intervals.csv", index=False, float_format="%.6f")
    print(results.query("slice == 'all'").to_string(index=False))


if __name__ == "__main__":
    run()
