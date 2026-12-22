"""Chronological queue and threshold selection. Only selection labels enter tuning."""
from itertools import product

import numpy as np
import pandas as pd

from .check_policy_design import CAPS, COSTS, DAILY_ANCHORS, METHODS, UNITS

BELOW, REPEAT, FULL, ADMIT = range(4)
SCORES = METHODS[2:]


def cut_name(value):
    return {np.inf: "none", -np.inf: "all"}.get(value, repr(float(value)))


def candidates(scores):
    if len(scores) < 420 or not np.isfinite(scores).all():
        raise ValueError("Invalid selection pool")
    ordered = np.sort(scores)[::-1]
    return [np.inf, *sorted({ordered[14 * k - 1] for k in DAILY_ANCHORS}, reverse=True), -np.inf]


class Arrivals:
    """Integer codes identify the day and customer-day. No outcomes in the queue."""

    def __init__(self, frame):
        if (frame.empty or not frame.index.is_unique or not frame.time.is_monotonic_increasing
                or str(frame.time.dt.tz) != "UTC" or frame.customer.isna().any()):
            raise ValueError("Invalid arrival order or keys")
        self.day, self.days = pd.factorize(frame.time.dt.normalize())
        self.pair, pairs = pd.factorize(pd.MultiIndex.from_arrays([self.day, frame.customer]))
        self.npairs = len(pairs)
        self.starts = np.flatnonzero(np.r_[True, np.diff(self.day) != 0])

    def route(self, scores, cutoff, cap, unit):
        if (unit not in UNITS or cap <= 0 or len(scores) != len(self.day)
                or not np.isfinite(scores).all() or np.isnan(cutoff)):
            raise ValueError("Invalid policy")
        qualifies = scores >= cutoff
        eligible = qualifies.copy()
        if unit == "customer_day":
            positions = np.flatnonzero(qualifies)
            first = np.unique(self.pair[positions], return_index=True)[1]
            eligible[:] = False
            eligible[positions[first]] = True
        # Prefix counts ensure later arrivals cannot displace an earlier admission.
        prefix = np.r_[0, eligible.cumsum()]
        accepted = eligible & (prefix[1:] - prefix[self.starts][self.day] <= cap)
        status = np.where(qualifies, FULL, BELOW).astype("int8")
        if unit == "customer_day":
            used = np.zeros(self.npairs, dtype=bool)
            used[self.pair[accepted]] = True
            status[qualifies & used[self.pair]] = REPEAT
        status[accepted] = ADMIT
        return status


def choose(choices, ratio):
    ranked = sorted(choices, key=lambda c: (c["false"] + ratio*c["missed"],
                                             c["reviews"], -c["cut"]))
    best = ranked[0]
    next_set = next((r for r in ranked if r["set_id"] != best["set_id"]), None)
    gap = (next_set["false"] - best["false"] + ratio*(next_set["missed"] - best["missed"])
           if next_set else None)
    return best["cut"], gap


def tune(frame, labels, context, ledger):
    if not labels.index.equals(frame.index) or not labels.isin([0, 1]).all():
        raise ValueError("Selection label alignment")
    y = labels.to_numpy(dtype=bool)
    if not y.any() or y.all():
        raise ValueError("Unsupported selection labels")
    arrivals = Arrivals(frame)
    frozen = {}
    for method in SCORES:
        scores = frame[method].to_numpy()
        grid = candidates(scores)
        for cap, unit in product(CAPS, UNITS):
            choices, sets = [], {}
            for cut in grid:
                accepted = arrivals.route(scores, cut, cap, unit) == ADMIT
                code = sets.setdefault(np.packbits(accepted).tobytes(), len(sets))
                choices.append(dict(cut=cut, set_id=code, reviews=int(accepted.sum()),
                                    ties=int((scores == cut).sum()), false=int((accepted & ~y).sum()),
                                    missed=int((~accepted & y).sum())))
            for ratio in COSTS:
                best, gap = choose(choices, ratio)
                frozen[method, cap, ratio, unit] = best
                for c in choices:
                    ledger.append(dict(**context, method=method, cap=cap, unit=unit, ratio=ratio,
                                       cutoff=cut_name(c["cut"]), chosen=c["cut"] == best,
                                       distinct_gap=gap, candidates=len(grid), set_id=c["set_id"],
                                       reviews=c["reviews"], ties=c["ties"], unflagged=c["false"],
                                       missed=c["missed"], cost=c["false"]+ratio*c["missed"]))
    return frozen


def lock(frame, frozen):
    arrivals = Arrivals(frame)
    results, cache = {}, {}
    for cap, ratio, unit, method in product(CAPS, COSTS, UNITS, METHODS):
        cut = (np.inf if method == "none" else -np.inf if method == "first"
               else frozen[method, cap, ratio, unit])
        key = method, cap, unit, cut
        if key not in cache:
            score = frame[method if method in SCORES else "amount"].to_numpy()
            status = arrivals.route(score, cut, cap, unit)
            status.flags.writeable = False
            cache[key] = status
        results[cap, ratio, unit, method] = (cut, cache[key])
    return results
