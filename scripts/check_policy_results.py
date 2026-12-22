"""Cross-check local policy outputs without refitting or opening any source archive."""
from .check_policy_design import protocol_digest
from .xente_quality import ROOT
import json
import pandas as pd
import numpy as np

FOLDER = ROOT / "data/private/policy_v1"


def read(table):
    return pd.read_csv(FOLDER / (table + ".csv"))


def check():
    manifest = json.loads((FOLDER / "manifest.json").read_text())
    assert manifest["protocol"] == protocol_digest()
    grid, weekly, daily, pooled = map(read, ["grid", "weekly", "daily", "pooled"])
    keys = ["lag","cap","ratio","unit","method"]
    periods = keys + ["week"]
    assert (len(weekly), len(daily), len(pooled)) == (1296, 9072, 432)
    assert not weekly.duplicated(periods).any() and not daily.duplicated(keys+["day"]).any()
    assert (daily.reviews + daily.unused == daily.cap).all()
    assert (daily.full_utc.notna() == daily.unused.eq(0)).all()
    assert (weekly.hits + weekly.missed == weekly["flags"]).all()
    assert (weekly.unflagged + weekly.hits == weekly.reviews).all()
    assert (weekly.cost == weekly.unflagged + weekly.ratio * weekly.missed).all()
    assert (weekly.both+weekly.only_amount+weekly.only_method+weekly.neither == weekly.payments).all()
    assert (weekly.below+weekly["repeat"]+weekly.overflow+weekly.reviews == weekly.payments).all()
    assert (weekly.below_flags+weekly.repeat_flags+weekly.overflow_flags == weekly.missed).all()
    for detail, whole, index, cols in [
        (daily, weekly, periods, ["reviews","hits","flags","unused","overflow","overflow_flags"]),
        (weekly, pooled, keys, ["payments","reviews","hits","flags","unflagged","missed","cost","delta"]),
    ]:
        expected = detail.groupby(index)[cols].sum()
        pd.testing.assert_frame_equal(expected, whole.set_index(index)[cols].sort_index(),check_dtype=False)
    selected = grid[grid.chosen].set_index(periods)
    assert len(selected)==864 and selected.index.is_unique
    assert selected.cutoff.equals(weekly.set_index(periods).loc[selected.index,"cutoff"])
    order = grid.assign(number=grid.cutoff.replace({"none":"inf","all":"-inf"}).astype(float))
    best = order.sort_values(["cost","reviews","number"],ascending=[True,True,False]).drop_duplicates(periods)
    assert best.chosen.all()
    amount = pooled[pooled.method.eq("amount")].set_index(keys[:-1])
    paired = pooled.join(amount[["cost","hits"]],on=keys[:-1],rsuffix="_amount")
    assert (paired.cost-paired.cost_amount == paired.delta).all()
    assert (paired.hits-paired.hits_amount == paired.gained-paired.lost).all()
    assert (pooled.payments==19718).all() and (pooled["flags"]==29).all()
    assert np.allclose(pooled.delta_per_1000, 1000*pooled.delta/pooled.payments)
    assert read("reliability").groupby(["method","lag"]).n.sum().eq(19718).all()
    print("All aggregate checks passed.")


if __name__ == "__main__":
    check()
