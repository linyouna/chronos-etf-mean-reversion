# Forecast-Gated ETF Mean Reversion

**A reproducible test of Chronos-Bolt-Tiny on eight Chinese and U.S. equity ETFs**

Can a pretrained time-series model identify better entry points after an ETF sell-off? We apply a frozen Chronos-Bolt-Tiny model to the standardized distance between each ETF's close and its recent price history. Its three-session forecast decides whether a simple long-or-flat strategy takes the next eligible trade.

[Read the paper](paper/preprint.pdf) · [Inspect the results](reproducibility/build/summary.csv) · [Reproduce the study](#reproduce-the-study) · [Audit the data](reproducibility/DATA-AUDIT.md)

![Chronos-Bolt-Tiny maps 128 historical gaps to the three-session forecast used by the trade-entry filter](docs/assets/architecture.png)

## What the experiment found

At a trading cost of **10 basis points per side**, the Chronos filter improved cumulative net price return by **2.99 percentage points in China** and reduced it by **3.07 points in the U.S.** Both paired 95% block-bootstrap intervals for the **annualized mean daily return difference** included zero.

| ETF basket | Buy and hold | Ungated rule | Rolling AR(1) | Chronos-Bolt-Tiny | Chronos vs. ungated |
| :--- | ---: | ---: | ---: | ---: | ---: |
| China | +7.93% | −11.56% | −11.56% | −8.57% | **+2.99 pp** |
| United States | +28.01% | +0.15% | +0.15% | −2.92% | **−3.07 pp** |

![Cumulative net asset value and running-peak drawdown by market and strategy](docs/assets/performance.png)

The U.S. buy-and-hold benchmark finished up 28.01% over this window. The long-or-flat strategies spent part of the sample in cash and captured fewer of those gains. In China, the Chronos filter reduced both the number of entries and the maximum drawdown relative to the ungated rule. Its final net return was still negative.

## How the test works

| Stage | Experiment |
| :--- | :--- |
| **Find a potential entry** | At each close, compare the current log price with the preceding 20 closes. A standardized gap of −1.5 or lower qualifies as a candidate. |
| **Forecast recovery** | Chronos-Bolt-Tiny uses the last 128 gaps. Admit a candidate if the forecast median three sessions ahead is at least 0.25 gap units above the current value. |
| **Replay the trades** | Give each ETF one-quarter of its basket's initial capital. Enter at the next open. Exit at the next open after the closing gap turns nonnegative or the position reaches the five-interval holding limit. |
| **Compare outcomes** | Keep the trading protocol fixed across the ungated rule, the rolling AR(1) filter, and Chronos. Evaluate forecast errors, entry selection, net returns, and drawdowns. |

| Sample | ETFs | Open-to-open intervals per ETF |
| :--- | :--- | ---: |
| China | 510300, 510500, 159915, 510050 | 440 |
| United States | SPY, QQQ, IWM, DIA | 458 |

The evaluation runs from **2 January 2025 to 30 October 2026**. Prices come from Tencent Securities and Nasdaq. Results use unadjusted local-currency prices and exclude distributions, interest, taxes, and currency conversion. The study covers a fixed universe and one historical window. See the [data and calendar audit](reproducibility/DATA-AUDIT.md) and [implementation notes](docs/METHODS.md).

## From price gaps to trade selection

### Where the candidates came from

| ETF close trajectories | Distribution of standardized gaps |
| :---: | :---: |
| ![Eight ETF close series normalized to their first evaluation close](paper/figures/prices.svg) | ![Gap distributions in China and the U.S., with the entry cutoff at minus 1.5](paper/figures/signals.svg) |

All eight normalized close series ended above their starting level. The entry cutoff selected **265** Chinese and **252** U.S. candidate observations. Most candidates coincided with another candidate in the same market on the same day, so a single sell-off could generate several signals at once.

### What the forecast changed

| Three-session forecast errors | Candidate admissions |
| :---: | :---: |
| ![Mean absolute error for persistence, AR(1) and Chronos on all forecasts and entry candidates](paper/figures/forecast.svg) | ![Counts of candidates accepted and filtered by method in each market](paper/figures/gate.svg) |

Chronos reduced candidate forecast error relative to persistence in both markets. AR(1) had the lowest candidate error and the stronger recovery rankings, but every AR(1) candidate cleared the primary cutoff. Its realized trades were identical to the ungated rule's. Chronos screened out **60 of 265** candidates in China and **32 of 252** in the U.S.

### Why forecast accuracy and trading returns diverged

| Predicted and observed recoveries | ETF-level return differences |
| :---: | :---: |
| ![Observed versus predicted recovery for each admitted or screened-out candidate](paper/figures/candidates.svg) | ![Return differences across individual ETF sleeves](paper/figures/assets.svg) |

In the fixed three-interval diagnostic, filtered U.S. candidates earned higher average gross returns than admitted candidates. A standardized gap can recover as the rolling reference changes, while the strategy earns the price move after the next-open fill. The gap forecast and the trade return measure different outcomes.

### How sensitive the comparison was

![Net returns under alternative one-way trading costs and forecast recovery cutoffs](paper/figures/sensitivity.svg)

Changing costs and the required recovery changes the size of the return gap. At the primary setting, Chronos ranked at the **55.5th percentile in China** and the **11.5th percentile in the U.S.** among random filters matched on per-ETF admissions.

![Paired block-bootstrap estimates and intervals for market-level daily return differences](paper/figures/uncertainty.svg)

The ten-session paired bootstrap gave annualized mean daily return differences of **+1.79 pp** in China (95% interval **−2.35 to +6.51 pp**) and **−1.73 pp** in the U.S. (**−4.21 to +0.11 pp**). These estimates answer a different question from the cumulative return gaps in the opening table. [Bootstrap results](reproducibility/build/bootstrap.csv) · [Supplemental diagnostics](reproducibility/supplemental-diagnostics.csv)

## Reproduce the study

Use Python 3.11. From the repository root, install the offline verification dependencies and check the committed results.

```sh
python -m pip install -r requirements.txt
python scripts/verify_results.py
```

This check recalculates NAV statistics, forecast errors, and bootstrap comparisons from the committed result files. [GitHub Actions workflow](.github/workflows/verify.yml)

To replay the strategy from the stored Chronos forecasts, use the original local input archive if you have it, or fetch the provider responses recorded in the manifest.

```sh
python scripts/reproduce.py --input-archive ../chronos-etf-mean-reversion-local-inputs.zip
python scripts/reproduce.py --fetch
```

The replay verifies input hashes and checks its results against the published CSVs. Add `--figures generated-figures` to regenerate the nine quantitative plots. For LaTeX compilation and fresh model inference, see [Methods and reproducibility](docs/METHODS.md).

## Repository map

| Path | Contents |
| :--- | :--- |
| [`paper/`](paper) | Preprint PDF, LaTeX sources, figure files, and the editable PowerPoint mechanism diagram |
| [`reproducibility/`](reproducibility) | Backtest and plotting code, forecast cache, data-source manifest, diagnostics, and result tables |
| [`scripts/`](scripts) | Offline verification and strategy replay |
| [`docs/`](docs) | Experimental details, reference and publication notes, and README previews |

[Editable mechanism diagram](paper/editable/chronos-bolt-figure-2-editable.pptx) · [Audit the 20 references](docs/REFERENCE-AUDIT.md) · [Publication setup](docs/PUBLISHING.md) · [Credits and asset terms](NOTICE.md)
