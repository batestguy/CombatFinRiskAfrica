"""Rebuild the private, aggregate-only Phase 0 timing report from the root."""

import hashlib
import io
import platform
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DAY = pd.Timedelta(days=1)


def load(prefix, name, key, columns):
    files = list(ROOT.glob(prefix + "*.zip"))
    if len(files) != 1:
        raise ValueError(f"Expected one archive for {prefix}, found {len(files)}")
    with ExitStack() as stack:
        z = stack.enter_context(ZipFile(files[0]))
        if name + ".zip" in z.namelist():
            z = stack.enter_context(ZipFile(io.BytesIO(z.read(name + ".zip"))))
        (member,) = [f for f in z.namelist() if Path(f).name == name + ".csv"]
        with z.open(member) as stream:
            data = pd.read_csv(stream, usecols=columns, encoding="latin1")
    if data.empty or data.isna().any().any() or not data[key].is_unique:
        raise ValueError(f"{name}: empty, missing required values or duplicate keys")
    return data, hashlib.sha256(files[0].read_bytes()).hexdigest()


def counts(frame):
    pos = int(frame.label.sum())
    return [len(frame), frame.customer.nunique(), pos, len(frame) - pos]


def split(frame, cutoff, end):
    past = frame.time < cutoff
    eligible = past & (frame.known < cutoff)
    train = frame[eligible]
    upcoming = frame[(frame.time >= cutoff) & (frame.time < end)]
    shared = len(set(train.customer) & set(upcoming.customer))
    return [*counts(train), int((past & ~eligible).sum()), *counts(upcoming), shared]


def mask_history(history, applications):
    joined = history.merge(
        applications[["customerid", "time"]],
        on="customerid",
        how="inner",
        validate="many_to_one",
    )
    if (pd.to_datetime(joined.creationdate) >= joined.time).any():
        raise ValueError("History includes a non-prior application")
    hidden = []
    for col in ["closeddate", "firstrepaiddate"]:
        date = pd.to_datetime(joined[col])
        joined[col] = date.where(date < joined.time)
        hidden.append(int(joined[col].isna().sum()))
    return joined, hidden


def table(header, rows):
    return "\n".join(
        "| " + " | ".join(map(str, row)) + " |"
        for row in [header, ["---"] * len(header), *rows]
    )


def main():
    c = "data-science-nigeria-challenge-1-loan-default-prediction"
    a, ch = load(
        c,
        "trainperf",
        "systemloanid",
        [
            "systemloanid",
            "customerid",
            "creationdate",
            "approveddate",
            "termdays",
            "good_bad_flag",
        ],
    )
    h, _ = load(
        c,
        "trainprevloans",
        "systemloanid",
        ["systemloanid", "customerid", "creationdate", "closeddate", "firstrepaiddate"],
    )
    x, xh = load(
        "xente-fraud-detection-challenge",
        "training",
        "TransactionId",
        ["TransactionId", "CustomerId", "TransactionStartTime", "FraudResult"],
    )
    if set(a.good_bad_flag) != {"Good", "Bad"} or set(x.FraudResult) != {0, 1}:
        raise ValueError("Unexpected target encoding")
    a["time"] = pd.to_datetime(a.creationdate)
    approved = pd.to_datetime(a.approveddate)
    if (
        (approved < a.time).any()
        or (a.termdays <= 0).any()
        or not a.customerid.is_unique
    ):
        raise ValueError("Check origination dates, terms or borrower keys")
    a["known"] = approved + pd.to_timedelta(a.termdays, unit="D")
    a["customer"] = a.customerid
    a["label"] = a.good_bad_flag.eq("Bad")
    joined, hidden = mask_history(h, a)
    x["time"] = pd.to_datetime(x.TransactionStartTime, utc=True)
    x["customer"] = x.CustomerId
    x["label"] = x.FraudResult
    last = a.time.max()
    terms = [
        [term, *counts(d), *counts(d[d.known < last])]
        for term, d in a.groupby("termdays")
    ]
    header = [
        "Train",
        "People",
        "+",
        "-",
        "Excluded",
        "Next",
        "People next",
        "Next +",
        "Next -",
        "Shared",
    ]
    loans = []
    for day in (8, 15, 22, 29):
        start = pd.Timestamp(2017, 7, day)
        loans.append([start.date(), *split(a, start, start + 7 * DAY)])
    fraud = []
    for date in ["2019-01-02", "2019-01-09", "2019-01-16", "2019-02-06"]:
        start = pd.Timestamp(date, tz="UTC")
        if not (x.time.min() < start - 14 * DAY and x.time.max() >= start + 7 * DAY):
            raise ValueError("Incomplete calendar coverage")
        for lag in (1, 7, 14):
            x["known"] = x.time + lag * DAY
            fraud.append([date, lag, *split(x, start, start + 7 * DAY)])
    reserved = x[(x.time >= start) & (x.time < start + 7 * DAY)]
    affected = reserved[reserved.label.eq(1)].groupby("customer").size()
    report = f"""# Can we test predictions on later records?

**Credit — hold model training.** The application span is shorter than two
successive 15-day terms. Even under immediate reporting at the estimated
due date, three sequential periods for fitting, calibration and evaluation
cannot mature in time. Keep the feature audit. Obtain longer dated cohorts
with actual outcome timestamps before testing a repayment model.

**Fraud — proceed with exploratory backtesting only.** The calendar allows
three development weeks and a reserved final week. A reported label has no
confirmation timestamp here. The gaps below are assumptions, so these splits
cannot establish operational performance.

## How to read the tables

Each cutoff starts a seven-day window. Training uses all earlier events
whose assumed outcome time is strictly before the cutoff. Excluded counts
earlier events still waiting for outcomes. Next counts all labelled events
in the following week, including its start and excluding its end. People
are distinct customer IDs. Shared counts customers present in both eligible
training and the next window. Plus means late or fraud. Minus means on-time
or unflagged. Only labelled files are used. No model was fitted.

## SuperLender · repeat loans

Applications run from {a.time.min()} to {last} in source clock time
(time zone unspecified). Use approval plus term as a proxy only. Grace
periods, a different due-date rule or reporting lags would change eligibility.
The last weekly window stops at the end of the observed July 30 cohort.

{table(["Cutoff", *header], loans)}

### Term coverage at the final application

{table(["Days", "Loans", "People", "Late", "On time", "Due", "People due", "Late due", "On time due"], terms)}

Of {len(a):,} applications, {int((a.known < last).sum()):,} were estimated due
before the final application. Among {len(joined):,} matched history rows,
the audit masked {hidden[0]:,} closure and {hidden[1]:,} first-payment
timestamps at or after application. Counts can overlap. {len(a) - joined.customerid.nunique()}
applicants lacked history. No test dates were reconstructed. Never use
approval time as an application feature or treat late payment as default.

## Xente · payments in UTC

{table(["Cutoff", "Lag days", *header], fraud)}

Reserve February 6–12, the last seven complete UTC dates before the
partial February 13. Only aggregate feasibility counts were inspected.
The {int(affected.sum())} reserved flags come from {len(affected)} customers.
The five most affected account for {int(affected.nlargest(5).sum())}.
Treat this as a small case study. Repeated events are not independent.
Use the weekly counts above to assess development sample size.
Use January 2–22 for rolling validation. Freeze all choices before the
reserved week. January 23–February 5 separates validation from the final
week for the longest delay. For each scenario refit only on eligible
history. Never select a delay based on final results.

Across {len(x):,} labelled events, {int(x.label.sum())} flags belong to
{x.loc[x.label.eq(1), "customer"].nunique()} customers. Five customers account
for {int(x.groupby("customer").label.sum().nlargest(5).sum())} flags.
Compare returning and unseen customers, account for clustering and
report weeks with few positives separately. If confirmation is slower
or selectively observed, rebuild the windows before drawing conclusions.

## Reproduction

Run `python scripts/split_feasibility.py` from the project root with
the two original private archives. Python {platform.python_version()}, pandas
{pd.__version__}. Deterministic counts, no sampling. Archive SHA-256:

- SuperLender (trainperf and trainprevloans) `{ch}`
- Xente (training) `{xh}`
"""
    dest = ROOT / "reports" / "split_feasibility.md"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
