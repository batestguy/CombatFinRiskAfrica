"""Count development blocks available for policy research. No scores or fitting."""
from itertools import combinations
from zipfile import ZipFile

import pandas as pd

from .xente_quality import END, ROOT, INPUTS, development, features
from .xente_ranking import WEEKS, select


def calendar(data):
    time = data.TransactionStartTime
    if time.empty or time.max() >= END:
        raise ValueError("Expected development data only")
    week = pd.Timedelta(days=7)
    for start in pd.date_range(end=END - week, periods=7, freq="7D"):
        block = data.loc[(time >= start) & (time < start + week)]
        flagged = block.loc[block.FraudResult.eq(1)]
        train = data.loc[time < start - week]
        positive = train.loc[train.FraudResult.eq(1)]
        yield [str(start.date()), len(train), len(positive), positive.CustomerId.nunique(),
               len(block), len(flagged), flagged.CustomerId.nunique(),
               flagged.TransactionStartTime.dt.normalize().nunique()]


def diagnostics(data):
    if data.TransactionStartTime.max() >= END:
        raise ValueError("Expected development data only")
    keys = ["CustomerId", "TransactionStartTime", "Amount", "ProviderId",
            "ProductId", "ChannelId"]
    for frame in (data, data.loc[data.TransactionStartTime >= WEEKS[0]]):
        repeated = frame.duplicated("BatchId", keep=False)
        print("Payments, shared-batch rows, flags on them, matching signatures, fractional amounts",
              len(frame), repeated.sum(), frame.loc[repeated, "FraudResult"].sum(),
              frame.duplicated(keys, keep=False).sum(), frame.Amount.mod(1).ne(0).sum())
    for lag in (1, 7, 14):
        for start in WEEKS:
            dates = [pd.Timestamp(row[0], tz="UTC") for row in calendar(data)]
            inner = [day for day in dates if day + pd.Timedelta(days=7 + lag) <= start][-2:]
            print("Lag, replay, selection weeks and training positives", lag, start.date(),
                  [(str(day.date()), int(data.loc[data.TransactionStartTime <
                    day - pd.Timedelta(days=lag), "FraudResult"].sum())) for day in inner])


def audit_ties(data):
    """Optional January refits in the ranking environment. No model selection."""
    import numpy as np
    from .xente_thresholds import score_week

    if data.TransactionStartTime.max() >= END:
        raise ValueError("Expected development data only")
    x = features(data[INPUTS])
    x["amount_abs"] = np.log1p(x.amount_abs)
    data = data.set_index("TransactionId").loc[x.index]
    batch = pd.concat([score_week(data, x, start) for start in WEEKS], verify_integrity=True)
    batch["day"] = batch.time.dt.normalize()
    batch["amount"] = data.Amount.abs()
    batch["flag"] = data.FraudResult
    counts = batch.loc[batch.flag.eq(1), "customer"].value_counts()
    boundary = counts.iloc[4]
    above = list(counts[counts > boundary].index)
    tied = counts[counts == boundary].index
    for method in ("score", "amount"):
        chosen = select(batch, method, 10, False)
        hit = batch.index.isin(chosen) & batch.flag.eq(1)
        totals = [int((hit & ~batch.customer.isin(above + list(group))).sum())
                  for group in combinations(tied, 5 - len(above))]
        print(method, "hits, hits after each possible exclusion", hit.sum(), sorted(totals))
        days = low = high = 0
        for _, group in batch.groupby("day"):
            floor = group.nlargest(10, method)[method].min()
            fixed = group.loc[group[method] > floor]
            pool = group.loc[group[method] == floor]
            slots = 10 - len(fixed)
            days += int(len(pool) > slots)
            low += int(fixed.flag.sum()) + max(0, slots - int(pool.flag.eq(0).sum()))
            high += int(fixed.flag.sum()) + min(slots, int(pool.flag.sum()))
        print("Days tied at slot 10, extreme hit bounds across ties", days, low, high)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--ties", action="store_true")
    args = parser.parse_args()
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with ZipFile(path) as archive, archive.open("training.csv") as stream:
        events = development(pd.read_csv(stream))
    print("Start | training N, flags, affected | week N, flags, affected, flag days")
    for row in calendar(events):
        print(*row)
    diagnostics(events)
    if args.ties:
        audit_ties(events)
