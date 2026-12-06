# Build and reproduce the paper

## Compile the manuscript

Use pdfLaTeX from the repository root:

```sh
cd paper
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

For Overleaf, import the contents of the [paper folder](../paper) and select `main.tex` as the root document. The [vector architecture](../paper/figures/model-native.pdf) was exported from the [editable PowerPoint source](../paper/editable/chronos-bolt-figure-2-editable.pptx).

## Run model inference from frozen weights

The default [strategy replay](../README.md#reproduce) uses the study's saved forecasts. To recompute forecasts, use a dedicated Python 3.11 environment with the full dependencies in [requirements.txt](../reproducibility/requirements.txt). Extract the local input archive into the `reproducibility/` directory of a working copy so it has a `raw/` folder with the original responses. The following commands update that working copy's results:

```sh
cd reproducibility
python -m pip install -r requirements.txt
python download_model.py
python run.py --prepare
python analysis_addendum.py --output supplemental-diagnostics.csv
python english_figures.py --output-dir ../generated-figures
```

The inference helper checks the downloaded model's SHA-256. The plotting script prefers Times New Roman and falls back to an installed serif. The paper folder contains the original publication-sized figures.

Read the [price and replication audit](../reproducibility/DATA-AUDIT.md) and the [reference audit](REFERENCE-AUDIT.md) for provenance and validation.

## Reproducibility appendix

### Data and signal timing

The OHLC snapshots span 11 March 2024 to 30 October 2026. Each market uses its own observed sessions without forward-filling holidays. The first execution open is 2 January 2025, using the preceding local close for the initial signal. The final open on 30 October 2026 is reserved for marking and liquidation. Each Chinese ETF contributes 440 open-to-open intervals and each U.S. ETF contributes 458. The input uses unadjusted prices. The return excludes distributions, cash interest, taxes, and currency conversion. See `reproducibility/DATA-AUDIT.md` for provider checksums and validation.

### Forecasts

At each close, the reference uses the previous 20 log closes, excluding the current close. The denominator is their population standard deviation with a floor of 1e-8. The recovery target uses the standardized gap recomputed at the third following close, so the reference window rolls forward. A smaller gap can reflect a changing reference as well as a price move.

The frozen Chronos-Bolt-Tiny checkpoint receives the latest 128 gaps, including the current one. It uses eight length-16 patches, a register token, four encoder layers, four decoder layers, and the decoder start token. Its native output has nine quantiles across 64 horizons. The experiment stores the 10th, 50th and 90th percentiles at horizon three. The median controls entries. The exact checkpoint hash and download location are recorded in `reproducibility/run.py` and `reproducibility/download_model.py`.

The rolling AR(1) fits the 127 consecutive pairs from the same 128 gaps. It computes the OLS slope with a denominator floor of 1e-12, clips the slope to [-0.98, 0.98], and recomputes the intercept so the fitted line passes through the means of the lagged and next observations. The forecast iterates the fitted rule three times starting from the current gap. Persistence carries the current gap forward for all three steps. A gap at or below -1.5 is a candidate. When a forecast filter is active, its three-step forecast must exceed the current gap by at least 0.25.

### Execution and accounting

Each market starts with four equally funded sleeves and never rebalances between them. Each sleeve is either fully invested in its ETF or in cash. Entries require a flat sleeve. The previous close determines the action at each open. Five completed holding intervals or a nonnegative previous closing gap trigger an exit. A sleeve that exits at an open can re-enter from the following open. A position change multiplies wealth by one minus the one-way fee, after which an invested sleeve earns the next open-to-open return. Liquidation at the last open applies the same fee to all remaining positions. Market NAV is the mean of the four normalized sleeve values. Buy-and-hold opens all four positions at the first evaluation open and closes them at the last. Fee sensitivity uses 0, 5, 10, and 20 basis points per side. The recovery-cutoff sweep uses 0.25, 0.50, 0.75, and 1.00 at ten basis points per side.

### Diagnostics

Point forecast errors and recovery classifications require an observed third close. AUC is the share of recovery/nonrecovery pairs ranked in the correct order, with half credit for ties. Gate counts omit the signal that maps to the liquidation-only open and include eligible signals observed while a sleeve is invested. The fixed-horizon diagnostic measures the gross return from open t+1 to open t+4 for candidates with both opens observed, regardless of position state.

Exposure is the share of sleeve-intervals held long. The zero-rate Sharpe ratio scales the daily mean divided by the sample standard deviation by the square root of 252. The paired circular block bootstrap resamples the market-level daily return differences. It uses 4,000 draws and reports the 2.5th and 97.5th percentiles for 252 times the mean daily difference. The main block length is ten sessions, with checks at five and twenty. The random filter draws candidate dates uniformly without replacement within each ETF, matching Chronos's admission count and replaying the same simulator for 4,000 draws at ten basis points per side. Its admission count can match Chronos while realized exposure and trade counts differ.
