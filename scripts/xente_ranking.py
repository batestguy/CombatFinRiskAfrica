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
    rows.append([*keys, len(batch), int(batch.alert.sum()), int(batch.alert.sum()) - len(found),
                 len(positives), len(found), positives.customer.nunique(), found.customer.nunique()])


def interval(positive, column):
    # Resample whole affected customers with paired selections held fixed.
    groups = positive.groupby("customer")[column].agg(["sum", "size"]).to_numpy()
    sample = np.random.default_rng(SEED).integers(len(groups), size=(5000, len(groups)))
    totals = groups[sample].sum(axis=1)
    return np.percentile(totals[:, 0] / totals[:, 1], [2.5, 97.5])


def run():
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
                                 flag=y[mask], activity=x.prior_1h[mask]))
        week["day"] = week.time.dt.normalize()
        week["tie"] = pd.util.hash_pandas_object(week.index).to_numpy()
        week["week"] = start.date().isoformat()
        week["seen"] = week.customer.isin(data.CustomerId[time < start])
        for lag in (1, 7, 14):
            train = eligible(time, start, lag)
            model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
            model.fit(x.loc[train], y.loc[train])
            week[f"logit_{lag}d"] = model.decision_function(x.loc[mask])
        weeks.append(week)
    events = pd.concat(weeks, verify_integrity=True)
    if len(events) != 19718 or events.flag.sum() != 29 or events.day.nunique() != 21:
        raise ValueError("Development cohort differs from timing audit")
    rows, bounds = [], []
    top = events[events.flag == 1].customer.value_counts().head(5).index
    for unique in (False, True):
        for cap in (5, 10, 20):
            for score in ("activity", "logit_1d", "logit_7d", "logit_14d"):
                alerts = select(events, score, cap, unique)
                batch = events.assign(alert=events.index.isin(alerts))
                if score == "activity":
                    baseline = batch.alert.astype(int)
                keys = [unique, cap, score]
                evaluate(batch, keys + ["all"], rows)
                for name, subset in batch.groupby("week"):
                    evaluate(subset, keys + [name], rows)
                for name, subset in [("returning", batch[batch.seen]), ("new", batch[~batch.seen]),
                                     ("outside_top5", batch[~batch.customer.isin(top)])]:
                    evaluate(subset, keys + [name], rows)
                positive = batch.assign(delta=batch.alert.astype(int) - baseline).query("flag == 1")
                bounds.append([*keys, *interval(positive, "alert"), *interval(positive, "delta")])
    names = ["one_per_customer", "daily", "method"]
    results = pd.DataFrame(rows, columns=names + [
        "slice", "payments", "reviews", "false_alerts", "flags", "hits", "affected", "reached"])
    results["precision"] = results.hits / results.reviews
    results["recall"] = results.hits / results["flags"]
    folder = ROOT / "reports"
    results.to_csv(folder / "xente_ranking.csv", index=False, na_rep="NA", float_format="%.6f")
    pd.DataFrame(bounds, columns=names + ["recall_low", "recall_high", "difference_low",
                                         "difference_high"]).to_csv(
        folder / "xente_intervals.csv", index=False, float_format="%.6f")
    print(results.query("slice == 'all'").to_string(index=False))


if __name__ == "__main__":
    run()
