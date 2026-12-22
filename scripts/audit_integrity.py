"""Aggregate checks only. No model fitting, record deletion, or per-event exports."""
import hashlib
from zipfile import ZipFile

import numpy as np
import pandas as pd

from .split_feasibility import load
from .xente_quality import END, FIELDS, ROOT, INPUTS, features

XENTE = "76f6542a2b6b4a5cd70bd84c1ab3335da6040a67e86e6abff6de74e12e8aafb4"
CREDIT = "d974f5177b5fc9060c8a27bda4623d5619f61d64d0c0e3926f366a97593ac7f1"
SIGNATURE = ["CustomerId", "TransactionStartTime", "Amount", "ProviderId", "ProductId", "ChannelId"]
WIDE = [c for c in FIELDS if c not in ("TransactionId", "FraudResult")]
JAN = pd.Timestamp("2019-01-02", tz="UTC")


def exact_units(values):
    """Represent source strings in hundredths for comparison only."""
    if values.isna().any() or not values.str.fullmatch(r"-?[0-9]{1,14}(?:[.][0-9]{1,2})?").all():
        raise ValueError("Unexpected amount precision or format")
    parts = values.str.lstrip("-").str.partition(".")
    magnitude = parts[0].astype("int64") * 100 + parts[2].str.ljust(2, "0").astype("int64")
    return magnitude.where(~values.str.startswith("-"), -magnitude)


def prepare(raw):
    if not raw.columns.is_unique or set(raw.columns) != set(FIELDS):
        raise ValueError("Unexpected fields")
    timestamps = pd.to_datetime(raw.TransactionStartTime, utc=True, errors="raise")
    if timestamps.isna().any() or not raw.TransactionStartTime.str.endswith("Z").all():
        raise ValueError("Expected UTC starts")
    d = raw.loc[timestamps < END].copy()
    if (d.empty or d.isna().any().any() or not d.TransactionId.is_unique
            or any(d[c].str.strip().eq("").any() for c in FIELDS)):
        raise ValueError("Missing data or duplicate transaction")
    if not (d.CurrencyCode.eq("UGX") & d.CountryCode.eq("256")
            & d.FraudResult.isin(["0", "1"])).all():
        raise ValueError("Unexpected units or outcome")
    d["TransactionStartTime"] = timestamps.loc[d.index]
    d["FraudResult"] = d.FraudResult.astype(int)
    d["Amount"] = exact_units(d.Amount)
    d["Value"] = exact_units(d.Value)
    if d.Value.lt(0).any():
        raise ValueError("Negative Value")
    return d


def groups(d, keys):
    g = d.groupby(keys, sort=False)
    repeated = g.size().gt(1)
    mask = d.duplicated(keys, keep=False)
    return dict(groups=int(repeated.sum()), rows=int(mask.sum()),
                flagged_groups=int((repeated & g.FraudResult.max().eq(1)).sum()),
                excess=int(mask.sum()-repeated.sum()), largest=int(g.size().max()),
                flags=int(d.loc[mask, "FraudResult"].sum()),
                mixed_flags=int(g.FraudResult.nunique().gt(1).sum()),
                multi_customer=int(g.CustomerId.nunique().gt(1).sum()),
                multi_batch=int(g.BatchId.nunique().gt(1).sum()),
                multi_time=int(g.TransactionStartTime.nunique().gt(1).sum()),
                both_signs=int((g.Amount.min().lt(0) & g.Amount.max().gt(0)).sum()))


def measures(d):
    gap = (d.Value - d.Amount.abs()).abs()
    fractional = d.Amount.mod(100).ne(0)
    repeated = d.duplicated("BatchId", keep=False)
    signature = d.duplicated(SIGNATURE, keep=False)
    cutoff = 50000 * 100
    masks = dict(all_rows=d.Amount.notna(), fractional=fractional,
                 fractional_value=d.Value.mod(100).ne(0), negative=d.Amount.lt(0),
                 small_gap=gap.between(1, 100), large_gap=gap.gt(100),
                 fractional_small=fractional & gap.between(1, 100),
                 value_threshold_changed=d.Value.ge(cutoff) != d.Amount.abs().ge(cutoff),
                 rounding_threshold_changed=((d.Amount.abs()+50)//100 >= 50000)
                                            != d.Amount.abs().ge(cutoff),
                 batch_and_signature=repeated & signature)
    return {name: (int(mask.sum()), int(d.loc[mask, "FraudResult"].sum()))
            for name, mask in masks.items()}


def history_sensitivity(d):
    """Compare two histories at the same event times, without removing evaluation rows."""
    output = {}
    for hours in (1, 24):
        changed = pd.Series(0, index=d.index, dtype="int64")
        delta = pd.Timedelta(hours=hours).value
        times = d.TransactionStartTime.dt.as_unit("ns").astype("int64")
        extra = d.duplicated(WIDE, keep="first")
        for customer, sub in d.loc[extra].groupby("CustomerId"):
            earlier = np.sort(times.loc[sub.index].to_numpy())
            target = times.loc[d.CustomerId.eq(customer)]
            changed.loc[target.index] = (earlier.searchsorted(target) -
                                         earlier.searchsorted(target - delta))
        output[hours] = changed
    return output


def credit_counts(d):
    if (d.isna().any().any() or not d.customerid.is_unique or not d.systemloanid.is_unique
            or set(d.good_bad_flag) != {"Good", "Bad"}):
        raise ValueError("Unexpected credit source")
    start = pd.to_datetime(d.creationdate)
    approved = pd.to_datetime(d.approveddate)
    terms = pd.to_numeric(d.termdays, errors="raise")
    if (start.isna().any() or approved.isna().any() or (approved < start).any()
            or not np.isfinite(terms).all() or terms.le(0).any() or terms.mod(1).ne(0).any()):
        raise ValueError("Invalid loan timing")
    due = approved + pd.to_timedelta(terms, unit="D")
    return pd.crosstab(due.lt(start.max()), d.good_bad_flag)


def credit():
    d, digest = load("data-science-nigeria-challenge-1-loan-default-prediction",
                     "trainperf", "systemloanid",
                     ["systemloanid", "customerid", "creationdate", "approveddate",
                      "termdays", "good_bad_flag"])
    if digest != CREDIT:
        raise ValueError("Unexpected credit archive")
    print("Credit proxy due before last application, label counts")
    print(credit_counts(d))


def chart(changed, crossings):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    navy, green = "#17354a", "#08776d"
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    fig.subplots_adjust(left=.12, right=.94, top=.68, bottom=.32, wspace=.65)
    fig.text(.05, .91, "XENTE   /   UGANDA     •     15 NOV 2018 – 22 JAN 2019 UTC", color=green, weight="bold")
    fig.text(.05, .79, "What changes if matching records count once?", fontsize=20, weight="bold", color=navy)
    panels = [
        ("Later payments with changed counts", ["24 hours", "1 hour"],
         [int(changed[h].gt(0).sum()) for h in (24, 1)], green),
        ("One-hour counts falling below", ["3 prior", "5 prior"], crossings, "#a45425"),
    ]
    for ax, (title, labels, values, colour) in zip(axes, panels):
        ax.set_title(title, loc="left", color=navy, pad=10, weight="bold", fontsize=11)
        bars = ax.barh(labels, values, height=.52, color=colour)
        ax.invert_yaxis()
        ax.set_xlim(0, max(values)*1.22)
        ax.bar_label(bars, padding=6, weight="bold", color=navy)
        ax.spines[:].set_visible(False)
        ax.set_xticks([])
        ax.tick_params(length=0, colors=navy)
    fig.text(.05, .20, f"Of {int(changed[1].gt(0).sum())} payments with changed hourly counts, {crossings[0]} fell below the activity threshold and {crossings[1]} below the velocity threshold.",
             fontsize=10, color=navy)
    fig.text(.05, .125, "Groups overlap. Each panel uses its own scale. The bars count payments, not fraud or changed decisions.", color=green)
    fig.text(.05, .05, f"Source  /  Xente training archive   •   {len(changed[1]):,} payments retained   •   Hypothetical history only   •   Private research", fontsize=9, color=navy)
    folder = ROOT / "data/private"
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / "xente_integrity.png", dpi=110)
    plt.close(fig)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--chart", action="store_true")
    args = parser.parse_args()
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    if hashlib.sha256(path.read_bytes()).hexdigest() != XENTE:
        raise ValueError("Unexpected source")
    with ZipFile(path) as archive, archive.open("training.csv") as source:
        d = prepare(pd.read_csv(source, dtype=str, keep_default_na=False))
    changed = history_sensitivity(d)
    prior = features(d[INPUTS]).prior_1h.reindex(d.TransactionId).to_numpy()
    without_extra = prior - changed[1].to_numpy()
    if (without_extra < 0).any():
        raise ValueError("History count mismatch")
    crossings = []
    for floor in (3, 5):
        crossed = (prior >= floor) & (without_extra < floor)
        crossings.append(int(crossed.sum()))
        print("Activity floor, changed development and January counts",
              floor, crossed.sum(), (crossed & d.TransactionStartTime.ge(JAN)).sum())
    for scope, frame in (("development", d), ("January", d.loc[d.TransactionStartTime >= JAN])):
        print(scope, "rows and provider flags", measures(frame))
        for name, keys in (("batch", ["BatchId"]), ("signature", SIGNATURE), ("wide", WIDE)):
            print(name, groups(frame, keys))
        print("Distinct flagged batches", frame.loc[frame.FraudResult.eq(1), "BatchId"].nunique())
        print("Largest gap in hundredths", (frame.Value-frame.Amount.abs()).abs().max())
        for hours, mask in changed.items():
            affected = frame.loc[mask.loc[frame.index].gt(0)]
            print("Hours, changed rows, changed flags", hours, len(affected), affected.FraudResult.sum())
    for start in pd.date_range(JAN, periods=3, freq="7D"):
        past = d.loc[d.TransactionStartTime < start]
        week = d.loc[d.TransactionStartTime.between(start, start+pd.Timedelta(days=7), inclusive="left")]
        print(start.date(), "rows sharing an earlier batch", int(week.BatchId.isin(past.BatchId).sum()))
    credit()
    if args.chart:
        chart(changed, crossings)


if __name__ == "__main__":
    main()
