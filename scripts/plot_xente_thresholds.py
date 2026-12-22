"""Render the private January score replay with matplotlib 3.11.1."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .xente_quality import ROOT


def draw():
    folder = ROOT / "data/private"
    table = pd.read_csv(folder / "xente_thresholds.csv")
    sample = table.query("period == 'replay' and cap == 10 and ratio == 10").set_index("cutoff")
    selected = sample.index[sample.selected].item()
    shown = sample.loc[sorted({.1, .25, .5, .75, selected})]
    labels = [f"{cut:g}" + (" *" if cut == selected else "") for cut in shown.index]
    extra = int(shown.loc[.1, "reviews"] - shown.loc[selected, "reviews"])
    hits = int(shown.loc[.1, "hits"] - shown.loc[selected, "hits"])
    navy, teal, amber = "#193549", "#007767", "#e6ac48"
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 5.5))
    fig.subplots_adjust(left=.1, right=.94, bottom=.26, top=.70, wspace=.38)
    fig.text(.05,.91,"XENTE    /    UGANDA      •      16–22 JAN 2019 UTC      •      DEVELOPMENT REPLAY",color=teal,weight="bold")
    fig.text(.05,.81,"What changes when the review cutoff rises?",fontsize=21,color=navy,weight="bold")
    for ax, title in [(left,"Payments reviewed"), (right,"Flagged payments missed")]:
        ax.set_title(title, loc="left", color=navy, weight="bold", pad=13)
        ax.set_yticks(range(len(shown)), labels)
        ax.set_ylim(len(shown)-.4,-.6)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=navy)
        ax.set_xticks([])
        ax.get_yticklabels()[shown.index.get_loc(selected)].set_weight("bold")
    left.set_xlim(0,shown.reviews.max()+3)
    left.barh(range(len(shown)),shown.hits,color=teal,height=.57)
    left.barh(range(len(shown)),shown.false_alerts,left=shown.hits,color="#c4d5dd",height=.57)
    right.set_xlim(0,shown.missed.max()+1)
    right.barh(range(len(shown)),shown.missed,color=amber,height=.57)
    for i, row in enumerate(shown.itertuples()):
        left.text(.4,i,f"{row.hits} flagged",color="white",va="center")
        left.text(row.reviews+.35,i,str(row.reviews),va="center",color=navy)
        right.text(row.missed+.08,i,f"{row.missed} of {row.missed + row.hits}",va="center",color=navy)
    fig.text(.05,.17,"* Selected on 2–8 January. Pale blue shows reviews without a flag. Daily limit of ten payments.",color=navy)
    fig.text(.05,.105,f"At 0.10 versus {selected:g}, reviews changed by {extra:+d} and flagged reviews by {hits:+d}.",color=teal,weight="bold")
    fig.text(.05,.045,"Source  /  Xente training data  ·  Illustrative capacity  ·  Scores are uncalibrated  ·  Private research",fontsize=9,color=navy)
    fig.savefig(folder / "xente_thresholds.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    draw()
