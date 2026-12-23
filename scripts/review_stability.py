"""Read frozen development summaries only. Keep derived diagnostics private."""
from pathlib import Path

import numpy as np
import pandas as pd


PRIVATE = Path(__file__).resolve().parents[1] / "data/private"
SCORE = ["week", "lag", "method"]
KEY = SCORE + ["cap", "unit", "ratio"]


def review():
    def read(name):
        return pd.read_csv(PRIVATE / "policy_v1" / f"{name}.csv")

    bins = read("reliability")
    scores = read("scores")
    grid = read("grid")
    weekly = read("weekly")
    rows = []
    for key, group in bins.groupby(SCORE):
        group = group.sort_values("lower")
        if len(group) != 10 or not np.allclose(group.lower, np.arange(10) / 10):
            raise ValueError("Incomplete reliability grid")
        used = group[group.n > 0]
        np.testing.assert_allclose(used.observed, used["flags"] / used.n)
        n = used.n.sum()
        expected = (used.predicted * used.n).sum()
        gap = ((used.predicted - used.observed).abs() * used.n).sum() / n
        rows.append((*key, n, used["flags"].sum(), expected, gap,
                     10 - len(used), group.n.iloc[1:].sum(), group.n.iloc[1:].max()))
    calibration = pd.DataFrame(rows, columns=SCORE + [
        "payments", "flags", "expected_flags", "bin_error", "empty_bins",
        "payments_ge_0_1", "largest_upper_bin"])
    calibration = calibration.merge(scores.dropna(subset=["ece"]), on=SCORE,
                                    validate="1:1")
    np.testing.assert_allclose(calibration.bin_error, calibration.ece, atol=1e-12)
    np.testing.assert_allclose(calibration["flags"] / calibration.payments,
                               calibration.prevalence)
    best = grid[grid.cost == grid.groupby(KEY).cost.transform("min")]
    ties = best.groupby(KEY).agg(best_cutoffs=("cutoff", "size"),
                                 best_queues=("set_id", "nunique")).reset_index()
    chosen = best[best.chosen].merge(ties, on=KEY, validate="1:1")
    result = chosen.rename(columns={"reviews": "selection_reviews"}).merge(
        weekly[KEY + ["cutoff", "reviews", "payments", "flags"]],
        on=KEY + ["cutoff"], validate="1:1").merge(scores, on=SCORE, validate="m:1")
    if len(result) != 864 or len(calibration) != 18:
        raise ValueError("Unexpected development coverage")
    counts = result[SCORE + ["payments", "flags"]].drop_duplicates()
    if len(calibration.merge(counts, validate="1:1")) != 18:
        raise ValueError("Bin totals disagree with replay")
    result = result.sort_values(KEY[1:] + ["week"])
    paths = result.groupby(KEY[1:]).cutoff
    if len(paths) != 288 or not paths.size().eq(3).all():
        raise ValueError("Incomplete cutoff paths")
    result["previous"] = paths.shift()
    result["changed"] = result.cutoff.ne(result.previous).where(result.previous.notna())
    return calibration, result


if __name__ == "__main__":
    calibration, result = review()
    destination = PRIVATE / "stability"
    destination.mkdir(exist_ok=True)
    calibration.to_csv(destination / "calibration.csv", index=False)
    result.to_csv(destination / "cutoffs.csv", index=False)
    print("Validated 18 reliability summaries and 288 three-week cutoff paths.")
