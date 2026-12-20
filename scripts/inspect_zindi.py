"""Read the two Zindi archives in memory and report aggregates only."""

import glob
import io
import zipfile

import pandas as pd

D = {}


def read(z):
    assert z.testzip() is None
    for f in z.namelist():
        if f.endswith(".zip"):
            read(zipfile.ZipFile(io.BytesIO(z.read(f))))
        if f.endswith(".csv"):
            D[f.split("/")[-1][:-4]] = pd.read_csv(z.open(f), encoding="latin1")


for f in glob.glob(
    "data-science-nigeria-challenge-1-loan-default-prediction*.zip"
) + glob.glob("xente-fraud-detection-challenge*.zip"):
    read(zipfile.ZipFile(f))
a, b, h, m, x, y = [
    D[k]
    for k in [
        "trainperf",
        "testperf",
        "trainprevloans",
        "traindemographics",
        "training",
        "test",
    ]
]

for name, d in D.items():
    print(
        name,
        d.shape,
        d.duplicated().sum(),
        d.isna().sum().loc[lambda v: v > 0].to_dict(),
    )
profiles = pd.concat([m, D["testdemographics"]]).drop_duplicates()
assert profiles.customerid.is_unique and set(profiles.customerid) == set(
    a.customerid
) | set(b.customerid)
print(
    "Profiles, missing from train alone",
    len(profiles),
    len(set(a.customerid) - set(m.customerid)),
)
print(a.good_bad_flag.value_counts(), a.termdays.value_counts())
print("Time-only test rows", b.creationdate.str.fullmatch(r"\d+:\d+\.\d+").sum())
print(
    "Due by last application estimate",
    (
        pd.to_datetime(a.approveddate) + pd.to_timedelta(a.termdays, unit="D")
        <= pd.to_datetime(a.creationdate).max()
    ).sum(),
)
j = h.merge(
    a[["customerid", "creationdate"]],
    on="customerid",
    suffixes=("", "_now"),
    validate="many_to_one",
)
print("No history", len(set(a.customerid) - set(h.customerid)))
for c in ["creationdate", "closeddate", "firstrepaiddate"]:
    print(c, (pd.to_datetime(j[c]) > pd.to_datetime(j.creationdate_now)).sum())
for d, e, c in [
    (a, b, "customerid"),
    (a, b, "systemloanid"),
    (x, y, "TransactionId"),
    (x, y, "CustomerId"),
]:
    print(c, d[c].nunique(), e[c].nunique(), len(set(d[c]) & set(e[c])))
for series in [a.creationdate, x.TransactionStartTime, y.TransactionStartTime]:
    print(series.min(), series.max())
print(x.groupby(x.TransactionStartTime.str[:7]).FraudResult.agg(["size", "sum"]))
print(
    "Frauds, customers, top five frauds",
    x.FraudResult.sum(),
    x[x.FraudResult == 1].CustomerId.nunique(),
    x.groupby("CustomerId").FraudResult.sum().nlargest(5).sum(),
)
print(
    "Value differences",
    (x.Amount.abs() != x.Value).sum(),
    (y.Amount.abs() != y.Value).sum(),
)
