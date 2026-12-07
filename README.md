<h1 align="center">Forecast-Gated ETF Mean Reversion</h1>

<p align="center"><strong>A zero-shot forecasting study in eight Chinese and U.S. equity ETFs</strong></p>

<p align="center">
  <a href="paper/preprint.pdf"><img src="docs/assets/badges/paper.png" width="181" height="86" alt="Paper: Read the PDF"></a>
  <a href="docs/METHODS.md"><img src="docs/assets/badges/python.png" width="181" height="86" alt="Python 3.11: Setup and methods"></a>
  <a href="#from-price-gaps-to-trade-selection"><img src="docs/assets/badges/figures.png" width="181" height="86" alt="Figure gallery: Browse 11 figures"></a>
  <a href="#reproduce-the-study"><img src="docs/assets/badges/reproduce.png" width="181" height="86" alt="Reproduction: Run the backtest"></a>
</p>

We test whether Chronos-Bolt-Tiny improves a simple ETF mean-reversion rule. The model forecasts how much a negative price gap will close over the next three sessions. We use that forecast to screen entries and compare the trades with an ungated rule and a rolling AR(1) filter. All three strategies use the same execution and exit rules.

![Chronos-Bolt-Tiny maps 128 historical gaps to the three-session forecast used by the trade-entry filter](docs/assets/architecture.png)

## Backtest results

At a trading cost of **10 basis points per side**, the Chronos filter improved cumulative net price return by **2.99 percentage points in China** and reduced it by **3.07 points in the U.S.** Both paired 95% block-bootstrap intervals for the **annualized mean daily return difference** included zero.

| ETF basket | Buy and hold | Ungated rule | Rolling AR(1) | Chronos-Bolt-Tiny | Chronos vs. ungated |
| :--- | ---: | ---: | ---: | ---: | ---: |
| China | +7.93% | −11.56% | −11.56% | −8.57% | **+2.99 pp** |
| United States | +28.01% | +0.15% | +0.15% | −2.92% | **−3.07 pp** |

![Cumulative net asset value and running-peak drawdown by market and strategy](docs/assets/performance.png)

The U.S. buy-and-hold benchmark finished up 28.01% over this window. The long-or-flat strategies spent part of the sample in cash and captured fewer of those gains. In China, the Chronos filter reduced both the number of entries and the maximum drawdown relative to the ungated rule. Its final net return was still negative.

| Implementation measure | China, ungated → Chronos | U.S., ungated → Chronos |
| :--- | ---: | ---: |
| Executed entries | 76 → 66 | 86 → 81 |
| Time invested | 20.34% → 17.61% | 19.60% → 18.34% |
| Maximum drawdown | −12.20% → −9.89% | −15.58% → −15.55% |

Chronos cut ten entries in China and five in the U.S. The return differences therefore include changes in market exposure and trading costs as well as which dates the model selected. [Full strategy metrics](reproducibility/build/summary.csv) · [Daily NAV paths](reproducibility/build/nav.csv)

## Data and strategy

Studies of short-horizon reversals motivate buying after a price decline. Work on execution costs shows that trading frequency and entry rules can change the returns from that signal. Time-series foundation-model benchmarks measure forecast transfer across datasets. This study joins those questions by evaluating a fixed forecast inside a trading decision with delayed execution and fees. [Prior work and reference audit](docs/REFERENCE-AUDIT.md)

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

The data audit checks the session calendar and the displayed OHLC fields for the last five sessions of each ETF. Earlier prices warm up the rolling calculation and forecasting window. Each market keeps its own sessions, and the final open is reserved for marking and liquidation. [Source manifest](reproducibility/data/sources.json)

## From price gaps to trade selection

### Where the candidates came from

| ETF close trajectories | Distribution of standardized gaps |
| :---: | :---: |
| ![Eight ETF close series normalized to their first evaluation close](docs/assets/gallery/prices.svg) | ![Gap distributions in China and the U.S., with the entry cutoff at minus 1.5](docs/assets/gallery/signals.svg) |

All eight normalized close series ended above their starting level. The entry cutoff selected **265** Chinese and **252** U.S. candidate observations. Most candidates coincided with another candidate in the same market on the same day, so a single sell-off could generate several signals at once.

### What the forecast changed

| Three-session forecast errors | Candidate admissions |
| :---: | :---: |
| ![Mean absolute error for persistence, AR(1) and Chronos on all forecasts and entry candidates](docs/assets/gallery/forecast.svg) | ![Counts of candidates accepted and filtered by method in each market](docs/assets/gallery/gate.svg) |

Chronos reduced candidate forecast error relative to persistence in both markets. AR(1) had the lowest candidate error and the stronger recovery rankings, but every AR(1) candidate cleared the primary cutoff. Its realized trades were identical to the ungated rule's. Chronos screened out **60 of 265** candidates in China and **32 of 252** in the U.S.

| Candidate metric | China, AR(1) / Chronos | U.S., AR(1) / Chronos |
| :--- | ---: | ---: |
| Three-session gap MAE | 0.878 / 0.970 | 1.141 / 1.155 |
| Recovery-ranking AUC | 0.649 / 0.560 | 0.642 / 0.588 |
| Candidates admitted | 265 / 205 | 252 / 220 |

Error, ranking and admission measure different decisions. AR(1)'s higher AUC did not translate into selection at the chosen recovery threshold because all of its scores cleared the cutoff. [Forecast accuracy](reproducibility/build/accuracy.csv) · [Admission counts by threshold](reproducibility/build/thresholds.csv)

### Why forecast accuracy and trading returns diverged

| Predicted and observed recoveries | ETF-level return differences |
| :---: | :---: |
| ![Observed versus predicted recovery for each admitted or screened-out candidate](docs/assets/gallery/candidates.svg) | ![Return differences across individual ETF sleeves](docs/assets/gallery/assets.svg) |

![Mean gross three-interval return after the next open, split by market and admission decision](docs/assets/entry-return-diagnostic.png)

In the fixed-horizon diagnostic, both Chinese admission groups lost money on average, with smaller losses among the admitted candidates. Filtered U.S. candidates earned **+0.76%** on average against **+0.19%** for admitted candidates. These are gross returns for observations with both required opens, measured under a common horizon. The realized strategy uses its own exit rule, existing positions and transaction fees. A standardized gap can also recover as the rolling reference changes, even when the price return after the next-open fill is weak. [Diagnostic values](reproducibility/supplemental-diagnostics.csv)

### How sensitive the comparison was

![Net returns under alternative one-way trading costs and forecast recovery cutoffs](docs/assets/gallery/sensitivity.svg)

Changing costs and the required recovery changes the size of the return gap. At the primary setting, Chronos ranked at the **55.5th percentile in China** and the **11.5th percentile in the U.S.** among random filters matched on per-ETF admissions.

![Paired block-bootstrap estimates and intervals for market-level daily return differences](docs/assets/gallery/uncertainty.svg)

The ten-session paired bootstrap gave annualized mean daily return differences of **+1.79 pp** in China (95% interval **−2.35 to +6.51 pp**) and **−1.73 pp** in the U.S. (**−4.21 to +0.11 pp**). These estimates answer a different question from the cumulative return gaps in the opening table. [Bootstrap results](reproducibility/build/bootstrap.csv) · [Supplemental diagnostics](reproducibility/supplemental-diagnostics.csv)

The evidence is specific to this ETF universe, evaluation window and execution convention. The backtest does not establish whether the same cutoff would hold up in another period or when ETF distributions are included.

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
