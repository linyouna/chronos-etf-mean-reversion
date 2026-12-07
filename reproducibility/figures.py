"""Render the paper's vector figures from the fixed backtest outputs."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "build"
ASSETS = ROOT / "paper" / "figures"
ASSETS.mkdir(parents=True, exist_ok=True)

INK = "#172C42"
MUTED = "#5C6D7E"
GRID = "#E3EAF0"
TEAL = "#087D73"
BLUE = "#36547A"
GRAY = "#687583"
GOLD = "#B46C3B"
MARKETS = ("China", "US")
TITLES = ("(a) China A-share ETFs", "(b) U.S. equity ETFs")

plt.rcParams.update({
    "font.family":"DejaVu Sans", "font.size":8, "axes.titleweight":"bold",
    "text.color":INK, "axes.labelcolor":INK, "axes.titlecolor":INK,
    "axes.edgecolor":"#B5C0CB", "axes.spines.top":False, "axes.spines.right":False,
    "xtick.color":MUTED, "ytick.color":MUTED, "xtick.major.size":2.8,
    "ytick.major.size":2.8, "axes.axisbelow":True, "grid.color":GRID,
    "grid.linewidth":.65, "legend.frameon":False, "pdf.fonttype":42,
    "svg.fonttype":"none",
})

def finish(fig, name):
    fig.savefig(ASSETS/f"{name}.pdf", facecolor="white")
    fig.savefig(ASSETS/f"{name}.svg", facecolor="white")
    plt.close(fig)

def workflow():
    fig = plt.figure(figsize=(7.35,2.63))
    ax = fig.add_axes([.01,.035,.98,.94], xlim=(0,100), ylim=(0,37))
    ax.axis("off")
    ax.text(1,35.1,"A   Signal and execution",fontweight="bold",fontsize=9.1)
    # Each box represents one stage in information order.
    steps = [
        (2,20,"Observed closes","20-session reference"),
        (26,20,"Standardized gap","128 gaps through close t"),
        (50,22,"Entry comparison","Rule / AR(1) / Chronos"),
        (76,22,"Next-open order","Long or cash"),
    ]
    for i,(x,width,title,detail) in enumerate(steps):
        accent = i==2
        patch = FancyBboxPatch((x,20.7),width,9.4,boxstyle="round,pad=.22,rounding_size=1.15",
                               edgecolor=TEAL if accent else "#B1C1CD",
                               facecolor="#E0F3EE" if accent else "#F2F6FA",lw=.8)
        ax.add_patch(patch)
        ax.text(x+width/2,26.6,title,fontsize=8.2,ha="center",fontweight="bold",color=TEAL if accent else INK)
        ax.text(x+width/2,23.3,detail,fontsize=7.05,ha="center",color=MUTED)
        if i<len(steps)-1:
            ax.annotate("",(steps[i+1][0]-.45,25.6),(x+width+.42,25.6),
                        arrowprops=dict(arrowstyle="-|>",linewidth=.9,color=INK,shrinkA=0,shrinkB=0))
    ax.text(1,15.8,"B   Trading clock",fontweight="bold",fontsize=9.1)
    ax.annotate("",(96,10.8),(4,10.8),arrowprops=dict(arrowstyle="-|>",lw=1.05,color="#A4B4C0"))
    moments = [(16,"Close t","Compute signal"),(43,"Open t+1","Execute and pay cost"),
               (69,"Open t+2","Mark first P&L"),(90,"Close t+3","Evaluate forecast")]
    for x,label,detail in moments:
        ax.scatter(x,10.8,s=28,facecolor=TEAL if x==43 else "white",edgecolor=TEAL,lw=1.25,zorder=4)
        ax.text(x,7.4,label,ha="center",fontweight="bold",fontsize=8)
        ax.text(x,3.8,detail,ha="center",color=MUTED,fontsize=7)
    finish(fig,"protocol")

def nav_plot():
    data=pd.read_csv(DATA/"nav.csv",parse_dates=["date"])
    fig,axes=plt.subplots(1,2,figsize=(7.35,2.75),sharey=True)
    series=[("Buy and hold",GRAY,(0,(4,2)),"Buy and hold"),("Rule",BLUE,"-","Rule / AR(1)"),
            ("Chronos",TEAL,"-","Chronos gate")]
    for ax,market,title in zip(axes,MARKETS,TITLES):
        for name,col,ls,label in series:
            df=data[(data.market==market)&(data.method==name)]
            ax.plot(df.date,df.nav,color=col,ls=ls,lw=1.5 if name=="Chronos" else 1.13,label=label)
        ax.axhline(1,color="#A8B5BF",lw=.7)
        ax.set_title(title,loc="left",fontsize=9)
        ax.grid(axis="y")
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1,5,9)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
        ax.set_xlim(pd.Timestamp("2025-01-01"),pd.Timestamp("2026-11-02"))
    axes[0].set_ylabel("Net asset value")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,bbox_to_anchor=(.5,.015),fontsize=8)
    fig.subplots_adjust(left=.092,right=.986,bottom=.237,top=.893,wspace=.16)
    finish(fig,"nav")

def forecast_plot():
    data=pd.read_csv(DATA/"accuracy.csv")
    fig,axes=plt.subplots(1,2,figsize=(7.35,2.52),sharex=True,sharey=True)
    colors=[GRAY,BLUE,TEAL]
    methods=["persistence","ar","chronos"]
    for ax,market,title in zip(axes,MARKETS,TITLES):
        for index,(name,color,label) in enumerate(zip(methods,colors,["Persistence","AR(1)","Chronos"])):
            vals=[float(data[(data.market==market)&(data["sample"]==subset)&(data.method==name)].mae.iloc[0])
                  for subset in ("All","Entry")]
            x=np.array([0,1])+(index-1)*.23
            ax.bar(x,vals,width=.205,color=color,label=label)
            for pos,val in zip(x,vals):
                ax.text(pos,val+.04,f"{val:.2f}",ha="center",fontsize=7,color=INK)
        ax.set_title(title,loc="left",fontsize=9)
        ax.grid(axis="y")
        ax.set_ylim(0,1.67)
        ax.set_xticks([0,1],["All origins","Entry candidates"])
    axes[0].set_ylabel("MAE of 3-session gap")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,bbox_to_anchor=(.5,.005))
    fig.subplots_adjust(left=.09,right=.99,bottom=.23,top=.88,wspace=.15)
    finish(fig,"forecast")

def sensitivity(export=finish, palette=(BLUE, TEAL, GRAY)):
    cost=pd.read_csv(DATA/"summary.csv")
    gate=pd.read_csv(DATA/"thresholds.csv")
    control, model, baseline = palette
    fig,axes=plt.subplots(2,2,figsize=(7.35,4.08))
    for j,(market,title) in enumerate(zip(MARKETS,TITLES)):
        ax=axes[0,j]
        for name,color,marker in [("Rule",control,"s"),("Chronos",model,"o")]:
            d=cost[(cost.market==market)&(cost.method==name)]
            ax.plot(d.cost,100*d.net,marker=marker,markersize=4,lw=1.55,color=color,
                    label="Rule / AR(1)" if name=="Rule" else "Chronos")
        ax.axhline(0,color="#9FABB9",lw=.72,ls=":")
        ax.set_title(title,loc="left",fontsize=9)
        ax.set_xticks([0,5,10,20])
        ax.set_xlabel("One-way cost (bp)")
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0))
        ax.grid(axis="y")
        ax.set_ylim(-17,7)
        bx=axes[1,j]
        for name,color,marker in [("AR(1)",control,"s"),("Chronos",model,"o")]:
            d=gate[(gate.market==market)&(gate.method==name)]
            bx.plot(d.threshold,100*d.net,marker=marker,markersize=4,lw=1.55,color=color,label=name)
        rule=cost[(cost.market==market)&(cost.method=="Rule")&(cost.cost==10)].net.iloc[0]
        bx.axhline(100*rule,color=baseline,lw=.85,ls="--",label="Rule")
        bx.axhline(0,color="#9FABB9",lw=.65,ls=":")
        bx.set_xticks([.25,.50,.75,1.0],["0.25","0.50","0.75","1.00"])
        bx.set_xlabel("Required predicted recovery")
        bx.yaxis.set_major_formatter(PercentFormatter(xmax=100,decimals=0))
        bx.grid(axis="y")
    axes[0,0].set_ylabel("Net return")
    axes[1,0].set_ylabel("Net return at 10 bp")
    for ax in axes[1,:]:
        ax.set_ylim(-14,8)
    axes[0,1].legend(loc="lower left",fontsize=7)
    axes[1,1].legend(loc="lower left",fontsize=7,ncol=3,columnspacing=.72,handlelength=1.3)
    fig.subplots_adjust(left=.11,right=.986,top=.925,bottom=.11,wspace=.21,hspace=.53)
    export(fig,"sensitivity")

if __name__=="__main__":
    workflow()
    nav_plot()
    forecast_plot()
    sensitivity()
