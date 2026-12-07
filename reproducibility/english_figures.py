"""Render the frozen experiment in the selected quantitative-finance style."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnchoredOffsetbox, HPacker, TextArea
from matplotlib.text import Text
from matplotlib.ticker import PercentFormatter

from figures import ROOT, DATA, sensitivity
from figures_extended import ETF_BASKETS, MARKETS, time_axis
from run import tradable_origins

DEST = ROOT / "english" / "figures"
WIDTH = 3.35
NAME = {"China": "China A-share ETFs", "US": "U.S. equity ETFs"}
F = pd.read_csv(DATA / "forecasts.csv")
TRADE = tradable_origins(F)
N = pd.read_csv(DATA / "nav.csv", parse_dates=["date"])
FRAME = "#20242A"
NAVY = "#18365D"
GOLD = "#AD741C"
JADE = "#087A58"
SLATE = "#637184"
LIGHT_NAVY = "#CBD5E2"
LIGHT_GOLD = "#E6C989"
# PDF points after inclusion in the PRIME manuscript (72 points per inch).
PRINT_WIDTH = {"performance": .89 * 468, "sensitivity": .77 * 468}
COLUMN_WIDTH = 225
PANEL_SIZE = 9
AXIS_SIZE = 8
DETAIL_SIZE = 7.5
SERIES = (
    ("Buy and hold", NAVY, "-", "D", "Buy and hold"),
    ("Rule", GOLD, "--", "^", "Rule / AR(1)"),
    ("Chronos", JADE, "-", "o", "Chronos gate"),
)
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "TeX Gyre Termes", "Liberation Serif", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 7.7, "axes.titlesize": 8.4, "axes.labelsize": 7.6,
    "axes.labelweight": "semibold", "text.color": FRAME,
    "axes.labelcolor": FRAME, "xtick.color": FRAME, "ytick.color": FRAME,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "grid.color": "#D8DCE1", "grid.linewidth": .42,
})

def write(fig, name):
    placed_width = PRINT_WIDTH.get(name, COLUMN_WIDTH)
    text_scale = fig.get_figwidth() * 72 / placed_width

    def format_text(label, size, weight="normal"):
        label.set_fontsize(size * text_scale)
        label.set_fontweight(weight)

    # Apply roles after plot construction so local plotting defaults cannot
    # change the sizes of legends, in-panel notes, or tick labels.
    for label in fig.findobj(Text):
        format_text(label, DETAIL_SIZE)
    for label in fig.texts:
        format_text(label, AXIS_SIZE, "bold")
    fig.align_ylabels()
    for ax in fig.axes:
        # Complete four-sided data frames, including shared-scale panels.
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(.94)
            spine.set_edgecolor(FRAME)
        ax.set_facecolor("white")
        ax.tick_params(which="major", direction="in", length=3.0, width=.73, color=FRAME)
        title = ax.get_title(loc="left")
        if title:
            ax.set_title(title, loc="left", fontsize=PANEL_SIZE * text_scale,
                         fontweight="bold", color=FRAME, pad=4 * text_scale)
        for axis in (ax.xaxis, ax.yaxis):
            format_text(axis.label, AXIS_SIZE, "bold")
    for suffix in ("pdf", "svg"):
        fig.savefig(DEST / f"{name}.{suffix}", facecolor="white")
    plt.close(fig)

def stack(height, sharex=True):
    fig, axes = plt.subplots(2, 1, figsize=(WIDTH, height), sharex=sharex)
    fig.subplots_adjust(left=.155, right=.975, top=.91, bottom=.145, hspace=.55)
    for i, (ax, market) in enumerate(zip(axes, MARKETS)):
        ax.set_title(f"({'ab'[i]}) {NAME[market]}", loc="left", fontsize=8.3, pad=5)
        ax.grid(axis="y")
    return fig, axes

def prices():
    fig, axes = stack(3.55, sharex=False)
    for ax, market in zip(axes, MARKETS):
        for ticker, color, style in zip(ETF_BASKETS[market], (NAVY, JADE, GOLD, SLATE),
                                        ("-", "-", "--", "-.")):
            x = pd.read_csv(ROOT / "data" / f"{ticker}.csv", parse_dates=["date"])
            x = x[x.date >= "2025-01-02"]
            ax.plot(x.date, x.close / x.close.iloc[0], label=ticker, color=color, lw=1.03, ls=style)
        ax.axhline(1, color="#838991", lw=.65)
        time_axis(ax)
        ax.set_ylim(.76, 2.22)
        ax.set_yticks([1, 1.5, 2])
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.16), ncol=4, fontsize=6.4,
                  borderaxespad=0, handlelength=1.15, columnspacing=.75)
    fig.supylabel("Close / first close", x=.025, fontsize=8, fontweight="semibold")
    fig.subplots_adjust(left=.17,bottom=.145,hspace=.71)
    write(fig, "prices")

def signal():
    fig, axes = stack(2.68)
    edges = np.arange(-9.5, 8.25, .25)
    for ax, market in zip(axes, MARKETS):
        vals = TRADE[TRADE.market==market].z
        tail = vals[vals <= -1.5]
        ax.hist(vals, edges, density=True, color=LIGHT_NAVY, linewidth=.24, edgecolor="white")
        ax.hist(tail, edges, weights=np.full(len(tail),4/len(vals)), color=JADE, linewidth=.24,
                edgecolor="white")
        ax.axvline(-1.5,color=FRAME,lw=.85,ls="--")
        ax.annotate(f"{len(tail)} of {len(vals):,}", (.025,.93), xycoords="axes fraction",
                    va="top",fontsize=6.6,fontweight="semibold")
        ax.set_xlim(-9.5,8)
        ax.set_ylim(0,.38)
        ax.set_yticks([0,.10,.20,.30])
    axes[-1].set_xlabel("Standardized price gap")
    fig.supylabel("Density", x=.024, fontsize=8, fontweight="semibold")
    write(fig, "signals")

def gate():
    fig, ax = plt.subplots(figsize=(WIDTH, 1.90))
    yaxis, labels = [], []
    for m,market in enumerate(MARKETS):
        c = TRADE[(TRADE.market==market)&(TRADE.z<=-1.5)]
        for j,(label,col) in enumerate((("AR(1)","ar"),("Chronos","chronos"))):
            y=3-m*2.4-j*.80
            n=len(c)
            keep=int((c[col]>=c.z+.25).sum())
            q=keep/n
            ax.barh(y,q,height=.56,color=JADE)
            ax.barh(y,1-q,left=q,height=.56,color=LIGHT_GOLD)
            ax.text(q/2,y,str(keep),ha="center",va="center",color="white",fontsize=7.1,fontweight="bold")
            if n-keep:
                ax.text((1+q)/2,y,str(n-keep),ha="center",va="center",fontsize=6.9)
            yaxis.append(y)
            labels.append(f"{'China' if m==0 else 'U.S.'}  {label}")
    ax.set_yticks(yaxis,labels)
    ax.set_xlim(0,1)
    ax.set_ylim(-.55,3.52)
    ax.set_xticks([0,.25,.5,.75,1])
    ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    ax.grid(axis="x")
    ax.set_xlabel("Share of candidate observations")
    fig.subplots_adjust(left=.29,right=.95,bottom=.265,top=.96)
    write(fig, "gate")

def accuracy():
    d=pd.read_csv(DATA/"accuracy.csv")
    fig,axes=stack(2.82)
    for ax,market in zip(axes,MARKETS):
        for i,(method,color,label) in enumerate(zip(("persistence","ar","chronos"),(NAVY,GOLD,JADE),
                                                       ("Persistence","AR(1)","Chronos"))):
            v=[d.loc[(d.market==market)&(d["sample"]==s)&(d.method==method),"mae"].iloc[0]
               for s in ("All","Entry")]
            x=np.arange(2)+(i-1)*.22
            ax.bar(x,v,width=.20,color=color,label=label)
            for k,value in zip(x,v):
                ax.text(k,value+.067,f"{value:.2f}",ha="center",fontsize=6.1)
        ax.set_ylim(0,1.76)
        ax.set_yticks([0,.5,1,1.5])
        ax.set_xticks([0,1],["All origins","Candidates"])
    fig.supylabel("Three-session MAE",x=.019,fontsize=8,fontweight="semibold")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,bbox_to_anchor=(.53,.001),
               handlelength=1.3,columnspacing=1)
    fig.subplots_adjust(left=.17,bottom=.19,hspace=.50)
    write(fig,"forecast")

def candidates():
    fig,axes=stack(3.28)
    for ax,market in zip(axes,MARKETS):
        d=F[(F.market==market)&(F.z<=-1.5)].dropna(subset=["actual"])
        x,y=d.actual-d.z,d.chronos-d.z
        ax.axvspan(.25,8,color="#F1F5F1",zorder=0)
        ax.axvline(.25,color=FRAME,ls="--",lw=.72)
        ax.axhline(.25,color=FRAME,ls="--",lw=.72)
        for mask,color,marker,size in ((y<.25,GOLD,"^",11),(y>=.25,JADE,"o",8)):
            ax.scatter(x[mask],y[mask],s=size,alpha=.68,color=color,marker=marker,edgecolors="none")
        ax.grid(False)
        ax.set_xlim(-8,8)
        ax.set_ylim(-.79,3.40)
        ax.set_xticks([-8,-4,0,4,8])
        ax.set_yticks([0,1,2,3])
        ax.text(.026,.93,f"n = {len(d)}",transform=ax.transAxes,va="top",fontsize=6.8,
                fontweight="semibold")
    axes[-1].set_xlabel("Observed three-session recovery")
    fig.supylabel("Chronos-predicted recovery",x=.014,fontsize=8,fontweight="semibold")
    fig.subplots_adjust(left=.155,bottom=.14)
    write(fig,"candidates")

def performance():
    fig,axes=plt.subplots(2,2,figsize=(7.14,4.09),sharex="col",sharey="row")
    for j, market in enumerate(MARKETS):
        terminal = [TextArea("Final return", textprops={"size": 7.2, "weight": "semibold"})]
        for method,color,style,marker,label in SERIES:
            d=N[(N.market==market)&(N.method==method)]
            axes[0,j].plot(d.date,d.nav,color=color,ls=style,lw=1.23,label=label,
                           marker=marker,markersize=2.6,markevery=55)
            axes[1,j].plot(d.date,d.nav/d.nav.cummax()-1,color=color,ls=style,lw=1.1)
            terminal.append(TextArea(f"{d.nav.iloc[-1]-1:+.2%}",
                                     textprops={"color": color, "size": 7.2, "weight": "bold"}))
        axes[0,j].set_title(f"({'ab'[j]}) {NAME[market]}",loc="left",fontsize=9)
        return_note = AnchoredOffsetbox(
            loc="upper left", child=HPacker(children=terminal, align="baseline", pad=0, sep=5),
            frameon=True, pad=.3, borderpad=.6,
        )
        return_note.patch.set(facecolor="white", edgecolor="none")
        axes[0,j].add_artist(return_note)
        for i,ax in enumerate(axes[:,j]):
            ax.axhline(1 if i==0 else 0,color="#858B93",lw=.65)
            ax.axvline(pd.Timestamp("2026-01-01"),color="#9AA1A8",lw=.68,ls=":",zorder=1)
            time_axis(ax)
    axes[0,0].set_ylabel("Net asset value")
    axes[0,0].set_ylim(top=axes[0,0].get_ylim()[1]+.065)
    axes[1,0].set_ylabel("Drawdown")
    axes[1,0].yaxis.set_major_formatter(PercentFormatter(xmax=1,decimals=0))
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,bbox_to_anchor=(.5,.006),fontsize=8)
    fig.subplots_adjust(left=.095,right=.985,bottom=.16,top=.90,hspace=.26,wspace=.14)
    write(fig,"performance")

def assets():
    d=pd.read_csv(DATA/"asset_metrics.csv",dtype={"ticker":str}).pivot(
        index=["market","ticker"],columns="method",values="net")
    fig,axes=stack(2.78)
    for ax,market in zip(axes,MARKETS):
        delta=(100*(d.loc[market].Chronos-d.loc[market].Rule)).sort_values()
        ax.axvline(0,color="#858B93",lw=.75)
        ax.barh(delta.index,delta,color=[JADE if x>0 else GOLD for x in delta],height=.55)
        for j,v in enumerate(delta):
            text=f"{v:+.2f}" if abs(v)>.005 else "0.00"
            ax.text(v+(.23 if v>=0 else -.23),j,text,va="center",
                    ha="left" if v>=0 else "right",fontsize=7)
        ax.set_xlim(-10,11)
        ax.set_xticks([-8,-4,0,4,8])
        ax.grid(False)
        ax.grid(axis="x")
    axes[-1].set_xlabel("Net return difference (pp)")
    fig.subplots_adjust(left=.185,bottom=.13,hspace=.44)
    write(fig,"assets")

def uncertainty():
    d=pd.read_csv(DATA/"bootstrap.csv")
    d=d[d.control=="Rule"].set_index("market")
    fig,ax=plt.subplots(figsize=(WIDTH,1.64))
    for y,m,col in zip((1,0),MARKETS,(JADE,NAVY)):
        low,mean,high=(100*d.loc[m,l] for l in ("low","mean","high"))
        ax.errorbar(mean,y,xerr=[[mean-low],[high-mean]],fmt="o",color=col,capsize=3,ms=4,lw=1.15)
        ax.text(mean,y+.24,f"{mean:+.2f}",ha="center",va="bottom",fontsize=7.0)
    ax.axvline(0,color=FRAME,ls="--",lw=.75)
    ax.set_yticks([1,0],["China","U.S."])
    ax.set_ylim(-.48,1.55)
    ax.set_xlim(-5.4,7.4)
    ax.set_xticks([-5,-2.5,0,2.5,5,7])
    ax.set_xlabel("Annualized mean net return difference (pp)")
    ax.grid(axis="x")
    fig.subplots_adjust(left=.165,right=.965,bottom=.31,top=.91)
    write(fig,"uncertainty")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEST)
    DEST = parser.parse_args().output_dir
    DEST.mkdir(parents=True, exist_ok=True)
    for draw in (prices,signal,gate,accuracy,candidates,performance,assets,uncertainty):
        draw()
    sensitivity(export=write, palette=(GOLD, JADE, NAVY))
