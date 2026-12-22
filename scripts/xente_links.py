"""Local, label-free Xente development audit. Run python -m scripts.xente_links."""

from collections import defaultdict
from itertools import groupby
from zipfile import ZipFile

import pandas as pd

from .xente_quality import END, ROOT

TIME = "TransactionStartTime"
LINKS = ["AccountId", "SubscriptionId"]
FIELDS = [TIME, "TransactionId", "CustomerId", *LINKS]


def development_links(raw):
    if set(raw.columns) != set(FIELDS) or not raw.columns.is_unique:
        raise ValueError("Expected only the five link fields")
    times = pd.to_datetime(raw[TIME], utc=True, errors="raise")
    if times.isna().any() or not raw[TIME].str.endswith("Z").all():
        raise ValueError("Expected UTC event starts")
    events = raw.loc[times < END, FIELDS].copy()
    events[TIME] = times.loc[events.index]
    if (events.empty or not events.TransactionId.is_unique
            or events.isna().any().any()
            or any(events[c].str.strip().eq("").any() for c in FIELDS[1:])):
        raise ValueError("Missing identifiers or duplicate payment")
    return events.sort_values(TIME, kind="stable").set_index("TransactionId")


def prior_others(events, link):
    """Count distinct other customers before each start, delaying all tied updates."""
    seen = defaultdict(set)
    counts = {}
    rows = events.sort_values(TIME)[[TIME, "CustomerId", link]].itertuples(name=None)
    for _, group in groupby(rows, key=lambda row: row[1]):
        batch = list(group)
        for payment, _, customer, key in batch:
            counts[payment] = len(seen[key]) - int(customer in seen[key])
        for _, _, customer, key in batch:
            seen[key].add(customer)
    return pd.Series(counts, dtype="int64").reindex(events.index)


def write_chart(rows, total):
    sections = []
    for label, linked, largest in rows:
        sections.append(f"""
        <section><h2>{label} links</h2>
        <p>{linked:,} of {total:,} payments ({linked / total:.1%}) had an earlier
        payment by another customer using the same identifier.</p>
        <div class="bar" aria-hidden="true"><div style="width:{largest / linked:.5%}"></div></div>
        <div class="labels"><strong>Largest identifier · {largest:,} ({largest / linked:.1%})</strong>
        <span>All others · {linked - largest:,} ({1 - largest / linked:.1%})</span></div></section>"""
        if linked else f"<section><h2>{label} links</h2>No earlier links.</section>")
    output = ROOT / "data/private/xente_links.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Xente | Shared payment identifiers</title>
    <style>body{font:17px/1.55 system-ui;color:#142e40;background:#f6f6ef;
    max-width:820px;margin:5vh auto;padding:0 5%}h1,h2{line-height:1.15}
    section{margin:2em 0;border-top:1px solid #aabbb8}.bar{background:#e2ad53}
    .bar div{height:32px;background:#076761}.labels{display:flex;flex-wrap:wrap;
    justify-content:space-between;gap:.4em;margin-top:.4em}strong{color:#075c58}
    aside{border-left:4px solid #076761;padding-left:1em}</style>
    <main>PRIVATE · XENTE UGANDA · 15 NOV 2018 – 22 JAN 2019 UTC
    <h1>How concentrated are shared payment identifiers?</h1>
    Each bar covers only payments with an earlier link. Teal marks the identifier
    with the most distinct customers over the full period. Gold covers the rest.
    """ + "".join(sections) + """
    <aside>Check what these identifiers represent
    before treating shared use as evidence of a relationship. No fraud labels were used.</aside>
    <p>Source · Xente training payments. Counts exclude simultaneous payments.
    A payment can appear in both bars. Full-period groups are descriptive only.</p>
    </main></html>""", encoding="utf-8")


def run():
    (path,) = ROOT.glob("xente-fraud-detection-challenge*.zip")
    with ZipFile(path) as archive, archive.open("training.csv") as stream:
        events = development_links(pd.read_csv(stream, usecols=FIELDS, dtype=str))
    print(pd.__version__, len(events), events.CustomerId.nunique(), events[TIME].min(),
          events[TIME].max())
    counts = {}
    rows = []
    for link in LINKS:
        degree = events.groupby(link).CustomerId.nunique()
        others = prior_others(events, link)
        counts[link] = others
        exposed = others.gt(0)
        # Full-window concentration is descriptive only. Never feed it into scoring.
        largest = events[link].isin(degree.index[degree == degree.max()])
        rows.append((link.removesuffix("Id"), int(exposed.sum()), int((exposed & largest).sum())))
        print(link, dict(keys=len(degree), shared=int(degree.gt(1).sum()),
                         max_customers=int(degree.max()), largest_keys=int(degree.eq(degree.max()).sum()),
                         exposed=int(exposed.sum()), largest_exposed=int((exposed & largest).sum()),
                         other_exposed=int((exposed & ~largest).sum()),
                         exposed_customers=events.loc[exposed, "CustomerId"].nunique()))
    print("Distinct pairs", len(events[LINKS].drop_duplicates()),
          "Different prior counts", int(counts[LINKS[0]].ne(counts[LINKS[1]]).sum()))
    write_chart(rows, len(events))


if __name__ == "__main__":
    run()
