"""Audit Xente development records and define the exploratory feature contract."""

import platform
from zipfile import ZipFile

import numpy as np
import pandas as pd

if __package__:
    from .split_feasibility import ROOT, table
else:
    from split_feasibility import ROOT, table

END = pd.Timestamp("2019-01-23", tz="UTC")
FIELDS = [
    "TransactionId",
    "BatchId",
    "AccountId",
    "SubscriptionId",
    "CustomerId",
    "CurrencyCode",
    "CountryCode",
    "ProviderId",
    "ProductId",
    "ProductCategory",
    "ChannelId",
    "Amount",
    "Value",
    "TransactionStartTime",
    "PricingStrategy",
    "FraudResult",
]
INPUTS = ["TransactionId", "CustomerId", "TransactionStartTime", "Amount"]


def development(data):
    if set(data.columns) != set(FIELDS):
        raise ValueError("Unexpected Xente schema")
    time = pd.to_datetime(data.TransactionStartTime, utc=True, errors="raise")
    if time.isna().any() or not data.TransactionStartTime.str.endswith("Z").all():
        raise ValueError("Expected UTC event times")
    d = data.loc[time < END].copy()
    d["TransactionStartTime"] = time.loc[d.index]
    if d.empty or d.isna().any().any() or not d.TransactionId.is_unique:
        raise ValueError("Missing data or duplicate transaction key")
    if (
        not d.FraudResult.isin([0, 1]).all()
        or not d.CurrencyCode.eq("UGX").all()
        or not d.CountryCode.eq(256).all()
    ):
        raise ValueError("Unexpected target or currency/country code")
    if not np.isfinite(d[["Amount", "Value"]]).all().all() or d.Value.lt(0).any():
        raise ValueError("Invalid amount or value")
    return d


def features(events):
    """One output per transaction, assuming immediate observation at event start."""
    if (
        set(events.columns) != set(INPUTS)
        or not events.TransactionId.is_unique
        or events.isna().any().any()
    ):
        raise ValueError("Only complete unique event inputs are allowed")
    d = events.set_index("TransactionId")
    t = d.TransactionStartTime
    if str(t.dt.tz) != "UTC" or not np.isfinite(d.Amount).all():
        raise ValueError("Expected UTC timestamps and finite amounts")
    out = pd.DataFrame(
        {
            "amount_abs": d.Amount.abs(),
            "is_credit": d.Amount.lt(0).astype(int),
            "hour_utc": t.dt.hour,
            "weekday_utc": t.dt.weekday,
        }
    )
    seconds = t.dt.as_unit("ns").astype("int64").to_numpy()
    for hours in [1, 24]:
        counts = np.zeros(len(d), dtype=int)
        for idx in d.groupby("CustomerId").indices.values():
            current = seconds[idx]
            ordered = np.sort(current)
            counts[idx] = ordered.searchsorted(current) - ordered.searchsorted(
                current - hours * 3600 * 10**9
            )
        out[f"prior_{hours}h"] = counts
    return out


def main():
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with ZipFile(path) as archive:
        d = development(pd.read_csv(archive.open("training.csv")))
        definitions = pd.read_csv(
            archive.open("Xente_Variable_Definitions.csv"), encoding="latin1"
        )
    if set(definitions.iloc[:, 0]) != set(FIELDS):
        raise ValueError("Source dictionary mismatch")
    f = features(d[INPUTS])
    gap = (d.Value - d.Amount.abs()).abs()
    ties = d.duplicated(["CustomerId", "TransactionStartTime"], keep=False)
    rows = []
    for category, group in d.groupby("ProductCategory"):
        g = gap.loc[group.index]
        rows.append(
            [
                category,
                len(group),
                g.eq(0).sum(),
                ((g > 0) & (g <= 1)).sum(),
                g.gt(1).sum(),
            ]
        )
    rows.append(
        [
            "All",
            len(d),
            gap.eq(0).sum(),
            ((gap > 0) & (gap <= 1)).sum(),
            gap.gt(1).sum(),
        ]
    )
    by_account = d.groupby("AccountId").CustomerId.nunique()
    report = f"""# Xente payment quality and baseline inputs

**Proceed with exploratory ranking only.** Use the six inputs below.
Confirmation times and actual field arrival times remain unknown. No
calibrated probability or operational performance claim is supported.

## Development boundary

The private training file was filtered to event times before 23 January
2019 UTC. Later timestamps were used only to select the boundary.
The February evaluation week, intervening gap and unlabelled test file
contributed no feature statistics. Source: [field dictionary](../docs/data_dictionary.md).

- {len(d):,} unique transactions, {d.CustomerId.nunique():,} customer IDs,
  {int(d.FraudResult.sum())} positive flags across {d.loc[d.FraudResult.eq(1), "CustomerId"].nunique()} customer IDs.
- All 16 fields match the supplied definitions by name. No parsed missing
  values or duplicate transaction keys. Currency UGX, country code 256.
- Signed amounts range from {d.Amount.min():,.2f} to {d.Amount.max():,.2f} UGX.
  Median absolute amount {d.Amount.abs().median():,.2f}, 99th percentile
  {d.Amount.abs().quantile(0.99):,.2f}. Preserve extremes. Fit any scaling on training only.

## Amount versus Value

Absolute gap in UGX. One shilling is a diagnostic boundary, not a correction.
The largest gap is {gap.max():,.2f} UGX. The file does not explain why.
Keep the original amount, exclude Value and the gap, and retain the rows.
Do not infer fees, rounding, fraud or losses from the difference.

{table(["Category", "Events", "Exact", "Above 0 to 1", "Above 1"], rows)}

## Identity and time

{int((by_account > 1).sum()):,} of {len(by_account):,} account IDs map to multiple
customers. The largest maps to {by_account.max():,}. No account-based identity
merges or shared-account fraud rules. {int(ties.sum()):,} events share a
timestamp with another event for the same customer. Exclude all simultaneous
events from each other's history. {int(f.prior_24h.eq(0).sum()):,} rows have no
observed event in the prior day. Zero can reflect incomplete early history.

## Frozen exploratory contract

{", ".join(f.columns)}. One row per transaction. Positive Amount denotes
a debit, negative a credit. Hour and weekday use UTC (Monday = 0).
Counts cover [start minus window, start) by customer, irrespective of labels.
They assume immediate event availability. Replay from ingestion timestamps
if available. Keep IDs outside predictors. Compare against a one-hour count
rule at equal review budgets. Use only historical events for warm-up.

Use the January 2, 9 and 16 development windows and the 1/7/14-day gaps
in [the timing report](split_feasibility.md). Keep model selection inside
development. No separate calibration window has been established. Report
rank metrics, reserve February 6–12, and avoid treating flags as independent.

## Rebuild

Run python scripts/xente_quality.py from the project root. Python
{platform.python_version()}, pandas {pd.__version__}, NumPy {np.__version__}.
No sampling, row exports or model training. See the timing report for
the archive fingerprint.
"""
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "xente_quality.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
