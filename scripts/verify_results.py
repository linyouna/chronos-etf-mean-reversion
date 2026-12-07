"""Verify the published NAV, summary, and forecast error artifacts."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPRO = Path(__file__).resolve().parents[1] / "reproducibility"
sys.path.insert(0, str(REPRO))

from run import ENTRY, RECOVERY, bootstrap, stats


def verify(root):
    build = root / "build"
    nav = pd.read_csv(build / "nav.csv")
    summary = pd.read_csv(build / "summary.csv").query("cost == 10")
    forecasts = pd.read_csv(build / "forecasts.csv")
    accuracy = pd.read_csv(build / "accuracy.csv")
    intervals = pd.read_csv(build / "bootstrap.csv")
    if len(forecasts) != 3600 or len(summary) != 8 or len(accuracy) != 12 or len(intervals) != 4:
        raise ValueError("Unexpected dimensions in the published experiment artifacts.")
    if forecasts.duplicated(["market", "ticker", "date"]).any():
        raise ValueError("The forecast cache contains duplicate origins.")
    quantiles = forecasts[["q10", "chronos", "q90"]].to_numpy()
    if not np.isfinite(quantiles).all() or (np.diff(quantiles, axis=1) < 0).any():
        raise ValueError("Published quantiles must be finite and ordered.")

    by_strategy = nav.groupby(["market", "method"])
    for row in summary.itertuples(index=False):
        path = by_strategy.get_group((row.market, row.method)).sort_values("date")
        values = path.nav.to_numpy()
        if len(values) != row.n + 1 or path.date.duplicated().any() or values[0] != 1:
            raise ValueError(f"Invalid NAV path for {row.market} / {row.method}.")
        for metric, actual in stats(values).items():
            np.testing.assert_allclose(actual, getattr(row, metric), atol=1e-12, rtol=0)

    for row in accuracy.itertuples(index=False):
        sample = forecasts.loc[forecasts.market.eq(row.market)].dropna(subset=["actual"])
        if row.sample == "Entry":
            sample = sample.loc[sample.z.le(ENTRY)]
        predicted_event = sample[row.method].ge(sample.z + RECOVERY)
        actual_event = sample.actual.ge(sample.z + RECOVERY)
        values = [len(sample), (sample[row.method] - sample.actual).abs().mean(), (predicted_event == actual_event).mean()]
        np.testing.assert_allclose(values, [row.n, row.mae, row.event_accuracy], atol=1e-12, rtol=0)

    for row in intervals.itertuples(index=False):
        paired = nav.loc[nav.market.eq(row.market)].pivot(index="date", columns="method", values="nav").sort_index()
        actual = bootstrap(paired.Chronos.to_numpy(), paired[row.control].to_numpy())
        np.testing.assert_allclose(actual, [row.mean, row.low, row.high], atol=1e-12, rtol=0)

    for market, table in summary.groupby("market"):
        net = table.set_index("method").net
        print(f"{market}: Chronos minus ungated rule = {100 * (net.Chronos - net.Rule):+.2f} pp")
    print("Verified 3,600 forecasts, 8 NAV paths, 12 accuracy rows, and 4 bootstrap comparisons.")


if __name__ == "__main__":
    verify(REPRO)
