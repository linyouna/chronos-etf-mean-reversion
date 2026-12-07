"""Build every empirical figure in the illustrated manuscript."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

from figures import (ROOT, DATA, MARKETS, TITLES, INK, MUTED, GRID, TEAL, BLUE, GRAY,
                     GOLD, finish, forecast_plot, nav_plot, sensitivity)
from run import MARKETS as ETF_BASKETS, ENTRY, RECOVERY

SERIES = (
    ("Buy and hold", GRAY, (0, (4, 2)), "Buy and hold"),
    ("Rule", BLUE, "-", "Rule / AR(1)"),
    ("Chronos", TEAL, "-", "Chronos gate"),
)

def panel_titles(axes):
    for ax, title in zip(axes, TITLES):
        ax.set_title(title, loc="left", fontsize=9)

def time_axis(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 5, 9)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%y-%m"))
    ax.set_xlim(pd.Timestamp("2025-01-01"), pd.Timestamp("2026-11-02"))
    ax.grid(axis="y")

def prices_plot():
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.80), sharey=True)
    for ax, market in zip(axes, MARKETS):
        for ticker, color, line in zip(ETF_BASKETS[market], (TEAL, BLUE, GOLD, GRAY),
                                       ("-", "-", (0, (4, 1.4)), (0, (2, 1.15)))):
            d = pd.read_csv(ROOT / "data" / f"{ticker}.csv", parse_dates=["date"])
            d = d[d.date >= "2025-01-02"]
            ax.plot(d.date, d.close / d.close.iloc[0], label=ticker, color=color, ls=line, lw=1.15)
        ax.axhline(1, lw=.65, color="#A8B5BF")
        time_axis(ax)
        ax.legend(loc="upper center", bbox_to_anchor=(.5, -.16), fontsize=7.2, ncol=4,
                  handlelength=1.45, columnspacing=.8)
    panel_titles(axes)
    axes[0].set_ylabel("Close / first close")
    fig.subplots_adjust(left=.094, right=.985, bottom=.24, top=.88, wspace=.15)
    finish(fig, "prices")

def signal_plot(f):
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.52), sharex=True, sharey=True)
    edges = np.linspace(-9.5, 8, 71)
    for ax, market in zip(axes, MARKETS):
        values = f.loc[f.market == market, "z"].to_numpy()
        values.sort()
        below = int(np.count_nonzero(values <= ENTRY))
        ax.hist(values, bins=edges, density=True, color="#B3C9DD", edgecolor="white", linewidth=.35)
        ax.hist(values[values <= ENTRY], bins=edges,
                weights=np.full(below, 1 / (len(values) * (edges[1]-edges[0]))),
                color=TEAL, edgecolor="white", linewidth=.35)
        ax.axvline(ENTRY, color=TEAL, lw=.9, ls=(0, (3, 2)))
        ax.text(.04, .93, f"Candidates: {below:,} / {len(values):,}", va="top",
                transform=ax.transAxes, fontsize=7.5, color=INK)
        ax.grid(axis="y")
        ax.set_xlabel("Standardized price gap")
        ax.set_xlim(-9.5, 8)
        ax.set_ylim(bottom=0)
    panel_titles(axes)
    axes[0].set_ylabel("Density")
    fig.subplots_adjust(left=.09, right=.986, bottom=.191, top=.877, wspace=.15)
    finish(fig, "signals")

def gate_plot(f):
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 1.98), sharex=True)
    for ax, market in zip(axes, MARKETS):
        candidates = f[(f.market == market) & (f.z <= ENTRY)]
        n = len(candidates)
        for y, col in enumerate(("ar", "chronos")):
            allowed = int((candidates[col] >= candidates.z + RECOVERY).sum())
            rejected = n - allowed
            p = allowed / n
            ax.barh(y, p, color=TEAL, height=.51, label="Pass" if y == 0 else "")
            if rejected:
                ax.barh(y, 1-p, left=p, color="#D9E5EE", height=.51, label="Filtered")
            ax.text(p/2, y, str(allowed), va="center", ha="center",
                    color="white", fontsize=8, fontweight="bold")
            if rejected:
                ax.text(p+(1-p)/2, y, str(rejected), va="center", ha="center", color=INK,
                        fontsize=8, fontweight="bold")
        ax.set_xlim(0, 1)
        ax.set_ylim(1.55, -.55)
        ax.set_yticks([0, 1], ["AR(1)", "Chronos"])
        ax.set_xticks([0,.25,.50,.75,1])
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x")
    panel_titles(axes)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, bbox_to_anchor=(.5,.015), fontsize=7.5)
    fig.subplots_adjust(left=.112, right=.974, bottom=.28, top=.81, wspace=.27)
    finish(fig, "gate")

def candidate_plot(f):
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.87), sharex=True, sharey=True)
    for ax, market in zip(axes, MARKETS):
        subset = f[(f.market == market) & (f.z <= ENTRY)].dropna(subset=["actual"])
        x = subset.actual - subset.z
        y = subset.chronos - subset.z
        ax.axvspan(RECOVERY, 8, color="#EEF8F5", zorder=0)
        ax.axvline(RECOVERY, color=GRAY, lw=.85, ls=(0,(3,2)))
        ax.axhline(RECOVERY, color=GRAY, lw=.85, ls=(0,(3,2)))
        ax.scatter(x[y < RECOVERY], y[y < RECOVERY], s=11, color=GRAY, alpha=.55,
                   edgecolors="none", label="Filtered")
        ax.scatter(x[y >= RECOVERY], y[y >= RECOVERY], s=12, color=TEAL, alpha=.65,
                   edgecolors="none", label="Passed")
        ax.set_xlabel("Observed 3-session recovery")
        ax.set_xlim(-8, 8)
        ax.set_ylim(-.78, 3.35)
        ax.text(.045,.93,f"{len(subset)} candidates",transform=ax.transAxes,va="top",fontsize=7.4)
        ax.grid(axis="y")
    panel_titles(axes)
    axes[0].set_ylabel("Chronos-predicted recovery")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, bbox_to_anchor=(.50,.012), fontsize=7.3)
    fig.subplots_adjust(left=.10,right=.985,bottom=.25,top=.88,wspace=.15)
    finish(fig, "candidates")

def drawdown_plot():
    d = pd.read_csv(DATA / "nav.csv", parse_dates=["date"])
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.55), sharex=True, sharey=True)
    for ax, market in zip(axes, MARKETS):
        for name, color, line, label in SERIES:
            group = d[(d.market == market) & (d.method == name)]
            drawdown = group.nav / group.nav.cummax() - 1
            ax.plot(group.date, drawdown, color=color, ls=line, label=label, lw=1.2)
        ax.axhline(0, lw=.65, color="#A8B5BF")
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        time_axis(ax)
    panel_titles(axes)
    axes[0].set_ylabel("Drawdown")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,bbox_to_anchor=(.5,.012),fontsize=7.5)
    fig.subplots_adjust(left=.099,right=.984,bottom=.237,top=.88,wspace=.15)
    finish(fig, "drawdown")

def asset_plot():
    d = pd.read_csv(DATA / "asset_metrics.csv", dtype={"ticker": str})
    d = d.pivot(index=["market", "ticker"], columns="method", values="net")
    fig, axes = plt.subplots(1, 2, figsize=(7.35, 2.35), sharex=True)
    for ax, market in zip(axes, MARKETS):
        values = ((d.loc[market]["Chronos"] - d.loc[market]["Rule"]) * 100).sort_values()
        ax.axvline(0, color="#A8B5BF", lw=.85)
        ax.barh(values.index, values, color=[TEAL if v > 0 else GOLD for v in values], height=.54)
        for y, value in enumerate(values):
            shown = 0 if abs(value) < .005 else value
            ax.text(value + (.22 if value >= 0 else -.22), y, f"{shown:+.2f}" if shown else "0.00",
                    ha="left" if value >= 0 else "right", va="center", fontsize=7.5)
        ax.set_xlim(-9.8, 10)
        ax.set_xlabel("Net return difference (pp)")
        ax.grid(axis="x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y",length=0)
    panel_titles(axes)
    fig.subplots_adjust(left=.117,right=.978,bottom=.22,top=.86,wspace=.30)
    finish(fig, "asset_delta")

def uncertainty_plot():
    d = pd.read_csv(DATA / "bootstrap.csv")
    d = d[d.control == "Rule"].set_index("market")
    fig, ax = plt.subplots(figsize=(7.35, 1.92))
    for y, market, color in zip((1, 0), MARKETS, (TEAL, BLUE)):
        row = d.loc[market]
        lo, m, hi = (100*row[x] for x in ("low","mean","high"))
        ax.errorbar(m, y, xerr=[[m-lo],[hi-m]], fmt="o", color=color,
                    lw=1.45, capsize=4, markersize=5)
        ax.text(hi+.28, y, f"{m:+.2f}  [{lo:+.2f}, {hi:+.2f}]",
                va="center", ha="left", color=INK, fontsize=7.6)
    ax.axvline(0,color=GRAY,lw=.95,ls=(0,(3,2)))
    ax.set_yticks([1,0], ["China", "U.S."])
    ax.set_ylim(-.55,1.55)
    ax.set_xlim(-5.4,11.4)
    ax.set_xticks([-5,-2.5,0,2.5,5,7.5,10])
    ax.set_xlabel("Annualized mean net return difference (pp)")
    ax.grid(axis="x")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y",length=0)
    fig.subplots_adjust(left=.10,right=.985,bottom=.27,top=.92)
    finish(fig, "uncertainty")

if __name__ == "__main__":
    forecasts = pd.read_csv(DATA / "forecasts.csv")
    assert len(forecasts) == 3600
    prices_plot()
    signal_plot(forecasts)
    gate_plot(forecasts)
    forecast_plot()
    candidate_plot(forecasts)
    nav_plot()
    drawdown_plot()
    asset_plot()
    sensitivity()
    uncertainty_plot()
