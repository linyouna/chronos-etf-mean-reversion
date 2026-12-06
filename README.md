# Forecast-Gated ETF Mean Reversion

Can a pretrained time-series model improve a simple mean-reversion rule? This preprint and replication project compare Chronos-Bolt-Tiny with a rolling AR(1) filter and an ungated rule on four Chinese and four U.S. equity ETFs.

[Read the paper](paper/preprint.pdf) · [Inspect the results](reproducibility/build/summary.csv) · [Reproduce the study](#reproduce) · [Data provenance](reproducibility/DATA-AUDIT.md)

![Chronos-Bolt-Tiny workflow from a price-gap history to a three-session median forecast](docs/assets/architecture.png)

## Results at a glance

The evaluation spans 2 January 2025 to 30 October 2026. The main backtest charges 10 basis points per side. Returns below are cumulative net price returns in local currency.

| ETF basket | Buy and hold | Ungated rule | Rolling AR(1) | Chronos-Bolt-Tiny | Chronos vs. ungated |
| --- | ---: | ---: | ---: | ---: | ---: |
| China | +7.93% | −11.56% | −11.56% | −8.57% | **+2.99 pp** |
| United States | +28.01% | +0.15% | +0.15% | −2.92% | **−3.07 pp** |

The paired 95% block-bootstrap intervals for the **annualized mean daily return differences** include zero in both baskets. The AR(1) gate admitted every candidate at the main cutoff, producing the same trades as the ungated rule. These comparisons describe eight ETFs over one historical window.

<details>
<summary>Show net asset value and drawdown</summary>

![Net asset value and drawdown paths for both ETF baskets](docs/assets/performance.png)

</details>

## Reproduce

Use Python 3.11. Start with the offline check of the published results from the repository root:

```sh
python -m pip install -r requirements.txt
python scripts/verify_results.py
```

The quick check recalculates NAV statistics, forecast errors, and bootstrap comparisons directly from the committed result files. GitHub Actions runs the same check.

For the full **strategy replay**, use the original local input archive or fetch the eight provider responses recorded in the manifest. Both options check the input hashes and replay the experiment from the 3,600 stored Chronos forecasts. Use either command:

```sh
python scripts/reproduce.py --input-archive ../chronos-etf-mean-reversion-local-inputs.zip
python scripts/reproduce.py --fetch
```

The fetch route requires access to the providers. The replay checks the normalized prices against the archived hashes and compares the results with the published CSVs. Add the option `--figures generated-figures` to regenerate the nine quantitative plots.

## Repository map

| Path | Contents |
| --- | --- |
| [`paper/`](paper) | PDF, LaTeX, ten vector figures, and the editable architecture diagram |
| [`reproducibility/`](reproducibility) | Backtest, plotting scripts, input manifest, forecast cache, and result CSVs |
| [`scripts/`](scripts) | Offline artifact checks and isolated strategy replay |
| [`docs/`](docs) | Methods, reference audit, and publishing notes |

[Build the manuscript or rerun model inference](docs/METHODS.md) · [Audit the 20 references](docs/REFERENCE-AUDIT.md) · [Publication setup](docs/PUBLISHING.md) · [Credits and asset terms](NOTICE.md)
