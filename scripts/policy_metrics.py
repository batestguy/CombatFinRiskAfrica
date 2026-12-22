"""Outcome accounting for locked queues. Return only aggregate tables."""
import numpy as np
import pandas as pd

from .policy_queue import ADMIT, BELOW, REPEAT, FULL, SCORES, Arrivals, cut_name
from .check_policy_design import PRIMARY

KEY = ["lag", "cap", "ratio", "unit", "method"]
RATES = {"precision": ("hits", "reviews"), "recall": ("hits", "flags"),
         "prevalence": ("flags", "payments"), "reviews_per_hit": ("reviews", "hits"),
         "coverage": ("covered_days", "flagged_days"), "cost_per_1000": ("cost", "payments")}


def score_metrics(frame, context, output):
    from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score

    y = frame.flag.to_numpy()
    for name in SCORES:
        s = frame[name].to_numpy(dtype=float)
        keys = dict(**context, method=name)
        record = dict(**keys, prevalence=y.mean(), median=np.median(s),
                      q95=np.quantile(s, .95), q99=np.quantile(s, .99),
                      q999=np.quantile(s, .999), maximum=s.max())
        if len(np.unique(y)) == 2:
            record.update(ap=average_precision_score(y, s), auc=roc_auc_score(y, s))
            precision, recall, _ = precision_recall_curve(y, s)
            # Keep steps where recall changes and their neighbours, without raw scores.
            edges = np.flatnonzero(np.diff(recall))
            for j in np.unique(np.r_[0, edges, edges+1, len(recall)-1]):
                output["pr"].append(dict(**keys, recall=recall[j], precision=precision[j]))
        if name in ("logistic", "tree"):
            bins = np.searchsorted(np.arange(1, 10)/10, s, side="right")
            record.update(brier=np.mean((s-y)**2), ece=0.)
            for j in range(10):
                part = bins == j
                record["ece"] += abs((s[part]-y[part]).sum()) / len(s)
                output["reliability"].append(dict(**keys, lower=j/10, upper=(j+1)/10,
                    n=int(part.sum()), flags=int(y[part].sum()),
                    predicted=s[part].mean() if part.any() else np.nan,
                    observed=y[part].mean() if part.any() else np.nan))
        output["scores"].append(record)


def rates(row):
    for name, (a, b) in RATES.items():
        row[name] = row[a] * (1000 if name == "cost_per_1000" else 1) / row[b] if row[b] else np.nan


def collect(frame, decisions, context, output):
    arrivals = Arrivals(frame)
    y = frame.flag.to_numpy(dtype=bool)
    customers = frame.customer.to_numpy()
    affected = set(customers[y])
    flagged_pairs = np.unique(arrivals.pair[y])
    stops = np.r_[arrivals.starts[1:], len(y)]
    for (cap, ratio, unit, method), (cut, status) in decisions.items():
        key = dict(**context, cap=cap, ratio=ratio, unit=unit, method=method)
        ref = decisions[cap, ratio, unit, "amount"][1] == ADMIT
        a = status == ADMIT
        found = y & a
        row = dict(**key, cutoff=cut_name(cut), payments=len(a), flags=int(y.sum()),
                   reviews=int(a.sum()), hits=int(found.sum()), missed=int((y & ~a).sum()),
                   unflagged=int((~y & a).sum()), affected=len(affected),
                   reached=len(set(customers[found])), flagged_days=len(flagged_pairs),
                   covered_days=int(np.isin(flagged_pairs, arrivals.pair[a]).sum()),
                   both=int((a & ref).sum()), only_method=int((a & ~ref).sum()),
                   only_amount=int((~a & ref).sum()), neither=int((~a & ~ref).sum()),
                   gained=int((found & ~ref).sum()), lost=int((~a & ref & y).sum()),
                   full_days=0, unused=cap*len(stops)-int(a.sum()))
        for kind, label in [(BELOW, "below"), (REPEAT, "repeat"), (FULL, "overflow")]:
            row[label] = int((status == kind).sum())
            row[label+"_flags"] = int((y & (status == kind)).sum())
        row["cost"] = row["unflagged"] + ratio * row["missed"]
        for label, displaced in [
            ("amount_admitted_method_full", ref & (status == FULL)),
            ("method_admitted_amount_full", a & (decisions[cap, ratio, unit, "amount"][1] == FULL)),
        ]:
            row[label] = int(displaced.sum())
            row[label+"_flags"] = int((displaced & y).sum())
        row["delta"] = row["cost"] - int((ref & ~y).sum() + ratio * (y & ~ref).sum())
        row["delta_per_1000"] = 1000 * row["delta"] / len(a)
        if (row["hits"]+row["unflagged"] != row["reviews"]
                or row["missed"] != sum(row[k+"_flags"] for k in ("below","repeat","overflow"))
                or row["gained"] - row["lost"] != row["hits"] - (ref & y).sum()):
            raise ValueError("Queue accounting mismatch")
        for i, (start, stop) in enumerate(zip(arrivals.starts, stops)):
            chunk = slice(start, stop)
            accepted = np.flatnonzero(a[chunk])
            n = len(accepted)
            if n > cap or (unit == "customer_day" and
                           len(np.unique(arrivals.pair[chunk][accepted])) != n):
                raise ValueError("Allocation rule violated")
            row["full_days"] += int(n == cap)
            over = status[chunk] == FULL
            output["daily"].append(dict(**key, day=str(arrivals.days[i].date()), reviews=n,
                unused=cap-n, overflow=int(over.sum()), overflow_flags=int((over & y[chunk]).sum()),
                flags=int(y[chunk].sum()), hits=int(found[chunk].sum()),
                full_utc=frame.time.iloc[start+accepted[-1]].isoformat() if n == cap else ""))
        rates(row)
        output["weekly"].append(row)
        # Internal sets prevent counting the same customer twice across weeks.
        output["_sets"].append((affected, set(customers[found])))


def finish(output):
    sets = output.pop("_sets", [])
    tables = {name: pd.DataFrame(rows) for name, rows in output.items()}
    weekly = tables["weekly"]
    if len(weekly) != 1296 or weekly.duplicated(KEY + ["week"]).any():
        raise ValueError("Incomplete weekly grid")
    totals = []
    for keys, group in weekly.groupby(KEY):
        row = dict(zip(KEY, keys))
        if "unsupported" in group and group.unsupported.notna().any():
            totals.append(dict(**row, unsupported="Incomplete test weeks", delta=np.nan))
            continue
        for col in group.columns:
            if col not in KEY + ["week", "cutoff", "affected", "reached", "unsupported",
                                 "delta_per_1000", *RATES]:
                row[col] = group[col].sum()
        row["affected"], row["reached"] = [len(set.union(*(sets[i][j] for i in group.index)))
                                          for j in (0, 1)]
        rates(row)
        for k in RATES:
            row[k+"_weekly_mean"] = group[k].mean()
            row[k+"_weeks"] = group[k].count()
        row["delta_per_1000"] = row["delta"] * 1000 / row["payments"]
        totals.append(row)
    pooled = pd.DataFrame(totals)
    lag, cap, ratio, unit = PRIMARY
    tree = pooled.loc[pooled.method.eq("tree")].copy()
    ref = tree.loc[(tree.lag == lag) & (tree.cap == cap) & (tree.ratio == ratio)
                   & (tree.unit == unit), "delta"].item()
    tree["reversal"] = tree.delta * ref < 0
    tree["opposite_signs_present"] = tree.delta.min() < 0 < tree.delta.max()
    tables["scenarios"] = tree
    tables["pooled"] = pooled
    return tables
