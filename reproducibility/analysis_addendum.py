"""Reproduce the supplemental diagnostics from the archived experiment."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from run import ENTRY, HORIZON, MAX_HOLD, RECOVERY, positions, tradable_origins


def placebo_paths(opens, gaps, is_candidate, accepted, draws, rng):
    """Randomly admit a fixed number of candidates, then replay each sleeve."""
    candidates = np.flatnonzero(is_candidate)
    admit = np.zeros((draws, len(gaps)), dtype=bool)
    if accepted:
        selected = np.argpartition(rng.random((draws, len(candidates))), accepted - 1, axis=1)
        admit[np.arange(draws)[:, None], candidates[selected[:, :accepted]]] = True

    fee = .001
    wealth = np.ones(draws)
    held = np.zeros(draws, dtype=bool)
    elapsed = np.zeros(draws, dtype=int)
    for k, (gap, gross) in enumerate(zip(gaps, opens[1:] / opens[:-1])):
        exit_now = held & ((gap >= 0) | (elapsed >= MAX_HOLD))
        enter_now = ~held & admit[:, k]
        held = (held & ~exit_now) | enter_now
        elapsed = np.where(held, elapsed + 1, 0)
        wealth *= np.where(exit_now | enter_now, 1 - fee, 1)
        wealth *= np.where(held, gross, 1)
    return wealth * np.where(held, 1 - fee, 1)


def block_interval(diff, length):
    n = len(diff)
    rng = np.random.default_rng(585)
    start = rng.integers(0, n, size=(4000, (n + length - 1) // length, 1))
    idx = ((start + np.arange(length)) % n).reshape(4000, -1)[:, :n]
    return np.quantile(252 * diff[idx].mean(axis=1), [.025, .975])


def recovery_auc(score, realized):
    """Probability that a randomly drawn recovery outranks a nonrecovery."""
    positives = int(realized.sum())
    negatives = len(realized) - positives
    ranks = score.rank(method="average")
    positive_rank_sum = ranks[realized].sum()
    positive_pairs = positives * (positives + 1) / 2
    return (positive_rank_sum - positive_pairs) / (positives * negatives)


def analyze(root):
    build = root / "build"
    f = pd.read_csv(build / "forecasts.csv", dtype={"ticker": str})
    nav = pd.read_csv(build / "nav.csv")
    portfolio = pd.read_csv(build / "summary.csv")
    assets = pd.read_csv(build / "asset_metrics.csv", dtype={"ticker": str})
    draws = 4000
    rng = np.random.default_rng(20261119)
    rows = []

    for market, market_forecasts in f.groupby("market", sort=True):
        full = market_forecasts.dropna(subset=["actual"])
        candidate_forecasts = full.loc[full.z.le(ENTRY)]
        for sample, frame in (("all", full), ("candidate", candidate_forecasts)):
            coverage = frame.actual.between(frame.q10, frame.q90).mean()
            rows.append(dict(market=market, diagnostic=f"quantile_coverage_{sample}", value=coverage))

        realized = candidate_forecasts.actual.sub(candidate_forecasts.z).ge(RECOVERY)
        passed = candidate_forecasts.chronos.sub(candidate_forecasts.z).ge(RECOVERY)
        diagnostics = {
            "accepted_recovery_rate": realized[passed].mean(),
            "filtered_recovery_rate": realized[~passed].mean(),
            "recovery_sensitivity": passed[realized].mean(),
            "recovery_specificity": (~passed[~realized]).mean(),
            "realized_recovery_rate": realized.mean(),
            "candidate_auc_chronos": recovery_auc(candidate_forecasts.chronos - candidate_forecasts.z, realized),
            "candidate_auc_ar": recovery_auc(candidate_forecasts.ar - candidate_forecasts.z, realized),
        }

        trade = tradable_origins(market_forecasts)
        placebo_sleeves = []
        event_samples = []
        holding_intervals = dict(shared=0, rule_only=0, chronos_only=0)
        active = trade.z.le(ENTRY)
        by_day = trade.loc[active].groupby("date").size()
        diagnostics["candidate_days"] = len(by_day)
        diagnostics["multi_ticker_candidate_share"] = by_day[by_day.gt(1)].sum() / active.sum()
        diagnostics["multi_ticker_candidate_days"] = by_day.gt(1).sum()
        for ticker, signals in trade.groupby("ticker", sort=True):
            prices = pd.read_csv(root / "data" / f"{ticker}.csv")
            start = prices.date.searchsorted(signals.date.iloc[0]) + 1
            opens = prices.open.iloc[start:].to_numpy()
            assert len(opens) == len(signals) + 1
            assert np.array_equal(prices.date.iloc[start - 1:-2], signals.date)
            eligible = signals.z.le(ENTRY)
            allowed = eligible & signals.chronos.sub(signals.z).ge(RECOVERY)
            placebo_sleeves.append(placebo_paths(
                opens, signals.z.to_numpy(), eligible.to_numpy(), int(allowed.sum()), draws, rng
            ))

            # A hypothetical entry at open t+1 exits at open t+4, after the target close.
            fixed_returns = opens[HORIZON:] / opens[:-HORIZON] - 1
            events = signals.iloc[:len(fixed_returns)].assign(fixed_return=fixed_returns)
            event_samples.append(events.loc[events.z.le(ENTRY)])

            gaps = np.r_[signals.z.to_numpy(), np.nan]
            predictions = np.r_[signals.chronos.to_numpy(), np.nan]
            rule = positions(gaps, None, 1, len(gaps)).astype(bool)
            model_held = positions(gaps, predictions, 1, len(gaps)).astype(bool)
            holding_intervals["shared"] += np.count_nonzero(rule & model_held)
            holding_intervals["rule_only"] += np.count_nonzero(rule & ~model_held)
            holding_intervals["chronos_only"] += np.count_nonzero(model_held & ~rule)

        events = pd.concat(event_samples)
        assert events.actual.notna().all()
        event_recovery = events.actual.sub(events.z).ge(RECOVERY)
        event_pass = events.chronos.sub(events.z).ge(RECOVERY)
        for label, selection in (("passed", event_pass), ("filtered", ~event_pass),
                                 ("recovered", event_recovery), ("below", ~event_recovery)):
            returns = events.loc[selection, "fixed_return"]
            diagnostics[f"fixed_horizon_{label}_n"] = len(returns)
            diagnostics[f"fixed_horizon_{label}_mean"] = returns.mean()
        diagnostics.update({f"holding_intervals_{key}": value for key, value in holding_intervals.items()})

        base = portfolio.query("market == @market and method == 'Rule' and cost == 10").net.iloc[0]
        model = portfolio.query("market == @market and method == 'Chronos' and cost == 10").net.iloc[0]
        placebo = np.mean(placebo_sleeves, axis=0) - 1 - base
        rows.append(dict(market=market, diagnostic="matched_gate_placebo", value=np.median(placebo),
                         low=np.quantile(placebo, .025), high=np.quantile(placebo, .975)))
        diagnostics["placebo_rank"] = np.mean(placebo <= model - base)

        by_method = nav[nav.market.eq(market)].pivot(index="date", columns="method", values="nav")
        daily = by_method[["Chronos", "Rule"]].pct_change().dropna()
        diff = daily.Chronos.sub(daily.Rule).to_numpy()
        for length in (5, 10, 20):
            low, high = block_interval(diff, length)
            rows.append(dict(market=market, diagnostic=f"paired_block_{length}",
                             value=252 * diff.mean(), low=low, high=high))

        ticker_return = assets[assets.market.eq(market)].pivot(index="ticker", columns="method", values="net")
        change = ticker_return.Chronos.sub(ticker_return.Rule)
        np.testing.assert_allclose(change.mean(), model-base, atol=1e-14)
        for ticker, delta in change.items():
            diagnostics[f"gain_omit_{ticker}"] = change.drop(ticker).mean()
            diagnostics[f"contribution_{ticker}"] = delta / len(change)
        rows.extend(dict(market=market, diagnostic=k, value=v) for k, v in diagnostics.items())

    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = analyze(args.root)
    if args.output:
        results.to_csv(args.output, index=False)
    else:
        print(results.to_string(index=False))
