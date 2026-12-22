"""Read-only paired cost checks on existing local policy tables. No model fitting."""
import numpy as np
import pandas as pd

from .check_policy_results import check, read, FOLDER

KEYS = ["lag", "cap", "ratio", "unit"]


def compare(pooled):
    if pooled.duplicated(KEYS + ["method"]).any() or len(pooled) != 432:
        raise ValueError("Expected one result per method and scenario")
    ref = pooled.loc[pooled.method.eq("amount")].set_index(KEYS)
    paired = pooled.join(ref[["reviews", "hits", "unflagged", "cost"]], on=KEYS, rsuffix="_base",
                         validate="many_to_one")
    paired["extra_reviews"] = paired.only_method - paired.only_amount
    paired["extra_hits"] = paired.gained - paired.lost
    paired["extra_unflagged"] = paired.extra_reviews - paired.extra_hits
    paired["miss_cost_change"] = -paired.ratio * paired.extra_hits
    checks = [
        paired.extra_reviews.eq(paired.reviews - paired.reviews_base),
        paired.extra_hits.eq(paired.hits - paired.hits_base),
        paired.extra_unflagged.eq(paired.unflagged - paired.unflagged_base),
        paired.delta.eq(paired.cost - paired.cost_base),
        paired.delta.eq(paired.extra_unflagged + paired.miss_cost_change),
        paired.missed.eq(paired.below_flags + paired.repeat_flags + paired.overflow_flags),
    ]
    if len(ref) != 72 or not all(c.all() for c in checks):
        raise ValueError("Inconsistent paired comparisons")
    return paired[KEYS + ["method", "extra_reviews", "extra_hits", "extra_unflagged",
                          "miss_cost_change", "delta", "gained", "lost"]]


def plot(paired, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    df = paired.query("method == 'tree' and ratio == 10")
    navy = "#193549"
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.7))
    fig.subplots_adjust(left=.11, right=.95, top=.65, bottom=.24, wspace=.4)
    fig.text(.055,.92,"XENTE   /   UGANDA     •     2–22 JANUARY 2019 UTC     •     PRIVATE DEVELOPMENT REPLAY",
             color="#007264", weight="bold")
    fig.text(.055,.825,"What changes the cost comparison?", fontsize=20, color=navy, weight="bold")
    fig.text(.055,.755,"LightGBM minus amount rule. Each missed flag costs ten unflagged reviews.", color=navy)
    for ax, unit, title in zip(axes, ["payment","customer_day"],
                               ["One slot per payment", "One review per customer per day"]):
        matrix = df.loc[df.unit.eq(unit)].pivot(index="lag", columns="cap", values="delta")
        if matrix.shape != (3,3) or matrix.isna().any().any():
            raise ValueError("Missing comparison")
        for (y,x), v in np.ndenumerate(matrix.to_numpy()):
            main = unit == "payment" and (y,x) == (1,1)
            fill = "#ceede7" if v < 0 else "#fae1c9" if v > 0 else "#eef1f3"
            ax.add_patch(Rectangle((x-.47,y-.45),.94,.9,facecolor=fill,
                                   edgecolor=navy if main else "none",linewidth=2))
            ax.text(x,y,f"{v:+.0f}",ha="center",va="center",color=navy,fontsize=16,weight="bold")
        ax.set(xlim=(-.5,2.5),ylim=(2.5,-.5),xlabel="Daily review slots")
        ax.set_xticks(range(3),matrix.columns)
        ax.set_yticks(range(3),[f"{lag} day" + ("s" if lag!=1 else "") for lag in matrix.index])
        ax.set_title(title,weight="bold",color=navy,pad=11)
        ax.tick_params(length=0,colors=navy)
        ax.spines[:].set_visible(False)
    fig.text(.055,.095,"Rows show assumed label delay. The outlined cell marks the primary setting. Negative values favour LightGBM.",color=navy)
    fig.text(.055,.04,"Illustrative cost units across the same payments. Each policy selects its own cutoff before each test week.",color=navy)
    fig.savefig(folder/"baseline_comparison.png",dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    check()
    results = compare(read("pooled"))
    folder = FOLDER.parent / "baseline_review"
    folder.mkdir(exist_ok=True)
    results.to_csv(folder/"paired.csv", index=False)
    plot(results, folder)
    print("Verified paired rows", len(results))
