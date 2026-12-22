"""Private policy graphics from aggregate results. No scores, events or fits loaded."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd
import numpy as np

from .xente_quality import ROOT
from .check_policy_design import TESTS

FOLDER = ROOT / "data/private/policy_v1"
NAVY, GREEN, ORANGE, BLUE = "#193549", "#007366", "#b45227", "#3765a3"
COLOURS = dict(amount=ORANGE, tree=GREEN, logistic=BLUE, activity="#87598e")
NAMES = dict(tree="LightGBM", amount="Amount", activity="Activity", logistic="Logistic")
WEEKS = [x.isoformat() for x in TESTS]
DATES = ["2–8 Jan", "9–15 Jan", "16–22 Jan"]
PRIMARY = "lag == 7 and cap == 10 and ratio == 10 and unit == 'payment'"


def read(name):
    return pd.read_csv(FOLDER / (name + ".csv"))


def header(fig, title, subtitle):
    fig.text(.065,.944,"XENTE   /   UGANDA      •      2–22 JANUARY 2019 UTC      •      PRIVATE DEVELOPMENT REPLAY",
             color=GREEN, weight="bold", fontsize=10)
    fig.text(.065,.86,title,color=NAVY,fontsize=19,weight="bold")
    fig.text(.065,.805,subtitle,color=NAVY,fontsize=11)


def save(fig, stem, note):
    fig.text(.065,.043,note,color=NAVY,fontsize=10)
    fig.savefig(FOLDER / (stem+".png"), dpi=125)
    plt.close(fig)


def main():
    plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,
                         "axes.edgecolor":"#a2b1b4","xtick.color":NAVY,"ytick.color":NAVY,
                         "axes.labelcolor":NAVY,"text.color":NAVY})
    weekly = read("weekly").query(PRIMARY)
    daily = read("daily").query(PRIMARY)
    fig, (left,right) = plt.subplots(1,2,figsize=(12,6),gridspec_kw={"width_ratios":[.9,1.55]})
    fig.subplots_adjust(left=.115,right=.96,bottom=.23,top=.67,wspace=.32)
    header(fig,"Review costs and workload by arrival time",
           "Ten daily slots. One missed flag costs ten unflagged reviews in this scenario.")
    vals = weekly.query("method=='tree'").set_index("week").loc[WEEKS,"delta_per_1000"]
    bound = max(1,abs(vals).max()*1.55)
    left.set_xlim(-bound,bound)
    left.axvline(0,color=NAVY,lw=1)
    left.barh(DATES,vals,color=[GREEN if v<0 else ORANGE for v in vals],height=.46)
    left.invert_yaxis()
    for i,v in enumerate(vals):
        left.text(v+np.sign(v)*bound*.035,i,f"{v:+.2f}",va="center",ha="right" if v<0 else "left")
    left.set_title("LightGBM minus amount",loc="left",weight="bold",pad=12)
    left.set_xlabel("Cost units per 1,000 payments")
    top=10
    for method,offset in [("amount",-.2),("tree",.2)]:
        df=daily.loc[daily.method.eq(method)].sort_values("day")
        right.bar(np.arange(2,23)+offset,df.reviews,width=.38,label=NAMES[method],color=COLOURS[method])
        for day,n in enumerate(df.overflow,2):
            if n:
                level=10.5+(offset>0)*1.35
                right.text(day+offset,level,f"+{n}",ha="center",fontsize=8,rotation=90,color=COLOURS[method])
                top=14
    right.axhline(10,ls="--",color=NAVY,lw=1)
    right.set_ylim(0,top+.9)
    right.set_xticks(range(2,23,2))
    right.set_xlabel("January day · dashed line marks capacity")
    right.set_title("Daily admissions",loc="left",weight="bold",pad=12)
    right.legend(loc="upper right",bbox_to_anchor=(1,1.17),ncol=2,frameon=False)
    save(fig,"cost_workload","Negative = lower cost for LightGBM.  " +
         ("+ labels count qualifying payments blocked by the daily cap." if top==14 else
          "No qualifying payment was blocked by capacity for either policy."))
    scores = read("scores").query("lag==7")
    fig, axes=plt.subplots(2,2,figsize=(12,8))
    fig.subplots_adjust(top=.704,bottom=.15,hspace=.78,wspace=.67,left=.115,right=.87)
    header(fig,"Did the cutoff move after each weekly refit?",
           "Bars span the median to the 99th percentile. Dots show maxima. Diamonds mark the selected cutoff.")
    for ax,method in zip(axes.flat,COLOURS):
        series=scores.loc[scores.method.eq(method)].set_index("week")
        cuts=weekly.loc[weekly.method.eq(method)].set_index("week").cutoff
        for j,w in enumerate(WEEKS):
            r=series.loc[w]
            ax.plot([r["median"],r.q99],[j,j],lw=6,color="#a2c8c3")
            ax.scatter(r.maximum,j,s=20,c=NAVY)
            if cuts[w] in ("none","all"):
                label=cuts[w]
            else:
                value=float(cuts[w])
                ax.scatter(value,j,marker="D",s=45,c=ORANGE)
                label=f"{value:,.0f}" if method=="amount" else f"{value:.4g}"
            ax.text(1.03,j,label,transform=ax.get_yaxis_transform(),va="center",fontsize=9)
        ax.set_yticks(range(3),DATES)
        ax.set_ylim(2.5,-.5)
        ax.set_xscale("symlog",linthresh=1 if method in ("amount","activity") else .0001)
        if method=="amount":
            ax.set_xlim(1,1e7)
            ax.set_xticks([10,1000,100000,10000000],["10","1k","100k","10m"])
        elif method=="activity":
            ax.set_xlim(0,2000)
            ax.set_xticks([0,1,10,100,1000],["0","1","10","100","1k"])
        else:
            ax.set_xlim(0,1.6)
            ax.set_xticks([0,.0001,.001,.01,.1,1],["0",".0001",".001",".01",".1","1"])
        ax.tick_params(axis="x",labelsize=9)
        ax.set_title(dict(amount="Amount · UGX",activity="Prior hour · payments").get(method,NAMES[method]+" · score"),loc="left",weight="bold")
    save(fig,"cutoffs","Each panel has its own scale with logarithmic spacing above the near-zero range. Cutoffs come from two earlier weeks.")
    curves=read("pr").query("lag==7")
    fig, axes=plt.subplots(1,3,figsize=(12,5.5),sharey=True)
    fig.subplots_adjust(left=.075,right=.97,top=.68,bottom=.24,wspace=.15)
    header(fig,"Precision and recall by test week","Each point follows a score threshold before queue capacity is applied. AP is average precision.")
    for i,(ax,w) in enumerate(zip(axes,WEEKS)):
        for method,c in COLOURS.items():
            block=curves.loc[(curves.method==method)&(curves.week==w)]
            row=scores.loc[(scores.method==method)&(scores.week==w)].iloc[0]
            ax.step(block.recall,block.precision,where="post",color=c,label=f"{NAMES[method]}  {row.ap:.3f}")
        ax.axhline(row.prevalence,color=NAVY,ls=":",lw=1)
        ax.set_title(DATES[i]+f"  ·  {row.prevalence:.2%} flagged",fontsize=11,loc="left")
        ax.set_xlabel("Recall")
        ax.legend(fontsize=8,framealpha=.85,loc="lower left")
        ax.set_xlim(-.01,1.01)
        ax.set_ylim(-.02,1.02)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.xaxis.set_major_formatter(PercentFormatter(1))
    axes[0].set_ylabel("Precision")
    save(fig,"precision_recall","Dotted baseline = weekly flag prevalence. Small numbers of flagged customers limit comparisons between curves.")


if __name__=="__main__":
    main()
