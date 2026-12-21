"""Audit strictly prior customer payment times without fitting a model."""
from itertools import groupby
from operator import itemgetter
from zipfile import ZipFile

import pandas as pd

if __package__:
    from .xente_quality import ROOT, development
else:
    from xente_quality import ROOT, development

TIME = "TransactionStartTime"
KEY = ["CustomerId", TIME]
COLUMNS = ["TransactionId", *KEY]


def elapsed(events):
    if (list(events.columns) != COLUMNS or events.isna().any().any()
            or not events.TransactionId.is_unique
            or str(getattr(events[TIME].dtype, "tz", None)) != "UTC"):
        raise ValueError("Expected unique complete payment keys and UTC times")
    instants = events[KEY].drop_duplicates().sort_values(TIME)
    instants["elapsed_seconds"] = (
        instants.groupby("CustomerId")[TIME].diff().dt.total_seconds()
    )
    result = events.merge(instants, on=KEY, validate="many_to_one", how="left")
    result["no_history"] = result.elapsed_seconds.isna()
    return result.set_index("TransactionId")[["elapsed_seconds", "no_history"]]


def main():
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with ZipFile(path) as archive, archive.open("training.csv") as source:
        events = development(pd.read_csv(source))[COLUMNS]
    result = elapsed(events)
    # Independent chronological replay. Update history only after each timestamp.
    latest = {}
    rows = events.sort_values(TIME).itertuples(index=False, name=None)
    for instant, batch in groupby(rows, key=itemgetter(2)):
        customers = set()
        for payment, customer, _ in batch:
            customers.add(customer)
            gap = result.at[payment, "elapsed_seconds"]
            if customer in latest:
                if gap != (instant - latest[customer]).total_seconds() or gap <= 0:
                    raise ValueError("Prior timestamp mismatch")
            elif not pd.isna(gap):
                raise ValueError("Unexpected history")
        latest.update(dict.fromkeys(customers, instant))
    tied = events.duplicated(KEY, keep=False).to_numpy()
    print("Payments, tied, missing history, tied without history")
    print(len(events), tied.sum(), result.no_history.sum(), result.no_history[tied].sum())
    print(result.elapsed_seconds.describe())


if __name__ == "__main__":
    main()
