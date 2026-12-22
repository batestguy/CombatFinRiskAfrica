"""Development-only chronological policy replay. No production decisions."""
from zipfile import ZipFile

import numpy as np
import pandas as pd

from .xente_quality import ROOT, INPUTS, development, features
from .xente_ranking import SEED, WEEKS, eligible

CUTS = (0, .001, .005, .01, .025, .05, .1, .25, .5, .75, 1.01)
CAPS = (5, 10, 20)
RATIOS = (1, 10, 50, 100)


def route(batch, cutoff, cap):
    """Batch is sorted in event order, with stable transaction hash for ties."""
    if not batch.time.is_monotonic_increasing or not batch.index.is_unique:
        raise ValueError("Expected ordered unique payments")
    qualifies = batch.score.ge(cutoff)
    return qualifies & (qualifies.groupby(batch.time.dt.normalize()).cumsum() <= cap)


def daily_capacity(batch, labels, cutoff, cap):
    accepted = route(batch, cutoff, cap)
    blocked = batch.score.ge(cutoff) & ~accepted
    flags = labels.loc[batch.index].eq(1)
    for day, group in batch.groupby(batch.time.dt.normalize()):
        admitted = group.loc[accepted.loc[group.index]]
        yield dict(day=day.date(), cap=cap, cutoff=cutoff, reviews=len(admitted),
                   unused=cap - len(admitted),
                   full_utc=admitted.time.iloc[-1].isoformat() if len(admitted) == cap else "",
                   blocked=int(blocked.loc[group.index].sum()),
                   blocked_flags=int((flags & blocked).loc[group.index].sum()))


def measure(batch, labels, cutoff, cap):
    accepted = route(batch, cutoff, cap)
    flags = labels.loc[batch.index].eq(1)
    hits = accepted & flags
    blocked = batch.score.ge(cutoff) & ~accepted
    by_customer = batch.loc[hits, "customer"].value_counts()
    return dict(cap=cap, cutoff=cutoff, reviews=int(accepted.sum()),
                unused=batch.time.dt.normalize().nunique() * cap - int(accepted.sum()), blocked=int(blocked.sum()),
                blocked_flags=int((blocked & flags).sum()), hits=int(hits.sum()),
                false_alerts=int((accepted & ~flags).sum()), missed=int((~accepted & flags).sum()),
                flagged_customers=batch.loc[flags, "customer"].nunique(),
                hit_customers=len(by_customer), largest_hits=int(by_customer.max()) if len(by_customer) else 0,
                precision=hits.sum() / accepted.sum() if accepted.any() else np.nan,
                recall=hits.sum() / flags.sum() if flags.any() else np.nan)


def choose(rows, ratio):
    return min(rows, key=lambda row: (row["false_alerts"] + ratio * row["missed"],
                                      row["reviews"], -row["cutoff"]))["cutoff"]


def score_week(data, x, start):
    from lightgbm import LGBMClassifier

    time = data.TransactionStartTime
    train = eligible(time, start, 7)
    mask = (time >= start) & (time < start + pd.Timedelta(days=7))
    model = LGBMClassifier(n_estimators=100, learning_rate=0.05, num_leaves=7,
                           min_child_samples=100, random_state=SEED, n_jobs=1,
                           deterministic=True, force_col_wise=True, verbosity=-1)
    model.fit(x.loc[train], data.FraudResult.loc[train])
    batch = pd.DataFrame(dict(time=time[mask], customer=data.CustomerId[mask],
                              score=model.predict_proba(x.loc[mask])[:, 1]))
    batch["tie"] = pd.util.hash_pandas_object(batch.index).to_numpy()
    if batch.time.dt.normalize().nunique() != 7 or not np.isfinite(batch.score).all():
        raise ValueError("Incomplete development week")
    return batch.sort_values(["time", "tie"])


def run():
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with ZipFile(path) as archive, archive.open("training.csv") as stream:
        data = development(pd.read_csv(stream))
    x = features(data[INPUTS])
    x["amount_abs"] = np.log1p(x.amount_abs)
    data = data.set_index("TransactionId").loc[x.index]
    early = score_week(data, x, WEEKS[0])
    validation = [measure(early, data.FraudResult, cut, cap) for cap in CAPS for cut in CUTS]
    frozen = {(cap, ratio): choose([r for r in validation if r["cap"] == cap], ratio)
              for cap in CAPS for ratio in RATIOS}
    later = score_week(data, x, WEEKS[2])
    replay = [measure(later, data.FraudResult, cut, cap) for cap in CAPS for cut in CUTS]
    rows = []
    for period, grid in [("validation", validation), ("replay", replay)]:
        for row in grid:
            for ratio in RATIOS:
                rows.append(dict(period=period, **row, ratio=ratio,
                                 cost=row["false_alerts"] + ratio * row["missed"],
                                 selected=row["cutoff"] == frozen[row["cap"], ratio]))
    table = pd.DataFrame(rows)
    output = ROOT / "data/private/xente_thresholds.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(output, index=False)
    daily = pd.DataFrame([row for cap, cut in sorted(set((c, v) for (c, _), v in frozen.items()))
                          for row in daily_capacity(later, data.FraudResult, cut, cap)])
    daily.to_csv(output.with_name("xente_threshold_daily.csv"), index=False)
    print(daily.groupby(["cap", "cutoff"]).agg(full=("full_utc", lambda s: s.ne("").sum()),
                                  blocked=("blocked", "sum"), unused=("unused", "sum")))
    accepted = route(later, frozen[10, 10], 10)
    affected = later.loc[data.FraudResult.loc[later.index].eq(1), "customer"]
    fixed = accepted.loc[affected.index]
    if affected.nunique() > 1:
        omitted = [fixed[affected != customer].mean() for customer in affected.unique()]
        print("Leave-one-customer-out recall range", min(omitted), max(omitted))
    else:
        print("Leave-one-customer-out recall undefined")
    print(len(early), len(later))
    print(table.loc[table.selected & table.period.eq("replay"),
                    ["cap","ratio","cutoff","reviews","hits","missed","blocked_flags","cost"]].to_string(index=False))
    print(table.loc[table.cap.eq(10) & table.ratio.eq(10),
                    ["period","cutoff","reviews","hits","blocked_flags","cost","flagged_customers","hit_customers","largest_hits"]].to_string(index=False))


if __name__ == "__main__":
    run()
