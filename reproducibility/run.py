"""Prepare the input snapshots and evaluate the frozen, causal trading protocol."""
from pathlib import Path
from hashlib import sha256
import json
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
BUILD = ROOT / "build"
DATA = ROOT / "data"
CN = {"510300": "sh510300", "510500": "sh510500", "159915": "sz159915", "510050": "sh510050"}
US = ("SPY", "QQQ", "IWM", "DIA")
MARKETS = {"China": list(CN), "US": list(US)}
START = "2025-01-01"
CUTOFF = "2026-10-30"
CONTEXT = 128
LOOKBACK = 20
HORIZON = 3
ENTRY = -1.5
RECOVERY = .25
MAX_HOLD = 5
COSTS = (0, 5, 10, 20)
METHODS = ("Rule", "AR(1)", "Chronos", "Buy and hold")
MODEL_HASH = "75068728d376d2bec670379eeef4bfb4d24c0cfe24d957451f8d19b447030a32"

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def prepare():
    DATA.mkdir(exist_ok=True)
    manifest = []
    for asset, ticker in CN.items():
        path = RAW / f"tencent-unadj-{asset}.json"
        node = read_json(path)["data"][ticker]
        frame = pd.DataFrame([row[:6] for row in node["day"]],
                             columns=["date", "open", "close", "high", "low", "volume"])
        source = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={ticker},day,2024-03-01,2026-10-31,1200,none"
        save_prices(frame, asset, path, source, manifest)
    for asset in US:
        path = RAW / f"nasdaq-{asset}.json"
        rows = read_json(path)["data"]["tradesTable"]["rows"]
        frame = pd.DataFrame(rows)
        source = f"https://api.nasdaq.com/api/quote/{asset}/historical?assetclass=etf&fromdate=2022-09-01&todate=2026-10-31&limit=5000"
        save_prices(frame, asset, path, source, manifest)
    (DATA / "sources.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

def save_prices(frame, asset, raw, source, manifest):
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.set_index("date").sort_index().loc["2024-03-11":CUTOFF, ["open", "high", "low", "close"]]
    frame = frame.apply(lambda c: pd.to_numeric(c.astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False)))
    if not (frame.index.is_unique and len(frame) >= 635 and np.isfinite(frame.to_numpy()).all()
            and (frame > 0).all().all() and (frame["high"] >= frame[["open", "close", "low"]].max(axis=1)).all()
            and (frame["low"] <= frame[["open", "close", "high"]].min(axis=1)).all()):
        raise ValueError(f"Malformed price history: {asset}")
    output = DATA / f"{asset}.csv"
    frame.to_csv(output)
    manifest.append(dict(symbol=asset, endpoint=source, first=str(frame.index[0].date()),
                         last=str(frame.index[-1].date()), rows=len(frame),
                         raw_sha256=sha256(raw.read_bytes()).hexdigest(),
                         csv_sha256=sha256(output.read_bytes()).hexdigest()))

def model_predict(contexts):
    import torch
    from chronos import BaseChronosPipeline

    torch.set_num_threads(6)
    model_dir = ROOT / "model"
    if sha256((model_dir / "model.safetensors").read_bytes()).hexdigest() != MODEL_HASH:
        raise ValueError("Pretrained file does not match its published SHA-256")
    pipe = BaseChronosPipeline.from_pretrained(str(model_dir), torch_dtype=torch.float32)
    batches = []
    with torch.inference_mode():
        for i in range(0, len(contexts), 96):
            tensor = torch.as_tensor(contexts[i:i+96], dtype=torch.float32)
            forecast, _ = pipe.predict_quantiles(tensor, prediction_length=HORIZON, quantile_levels=[.1, .5, .9])
            batches.append(forecast[:, HORIZON-1, :].cpu().numpy())
            if i % 480 == 0:
                print(f"Chronos {min(i+96,len(contexts))}/{len(contexts)}", flush=True)
    return np.concatenate(batches)

def ar_forecast(context):
    x, y = context[:-1], context[1:]
    slope = np.dot(x-x.mean(), y-y.mean()) / max(np.dot(x-x.mean(), x-x.mean()), 1e-12)
    slope = float(np.clip(slope, -.98, .98))
    intercept = y.mean() - slope*x.mean()
    value = float(context[-1])
    for _ in range(HORIZON):
        value = intercept + slope*value
    return value

def signals(prices):
    p = np.log(prices["close"])
    previous = p.shift().rolling(LOOKBACK)
    return (p-previous.mean()) / previous.std(ddof=0).clip(lower=1e-8)

def positions(z, forecast, first, stop, recovery=RECOVERY):
    sequence = []
    held = 0
    elapsed = 0
    for k in range(first, stop):
        t = k-1
        if held and (z[t] >= 0 or elapsed >= MAX_HOLD):
            held, elapsed = 0, 0
        elif not held and z[t] <= ENTRY and (forecast is None or forecast[t] >= z[t]+recovery):
            held, elapsed = 1, 0
        sequence.append(held)
        elapsed += held
    return np.asarray(sequence, dtype=int)

def combined_nav(asset_open, asset_pos, fee):
    multiplier = 1 + asset_pos * (asset_open[1:] / asset_open[:-1]-1)
    orders = np.abs(np.diff(np.r_[0, asset_pos]))
    multiplier *= 1-fee*orders
    multiplier[-1] *= 1-fee*asset_pos[-1]
    return np.r_[1., np.cumprod(multiplier)]

def stats(nav):
    returns = np.diff(nav)/nav[:-1]
    peak = np.maximum.accumulate(nav)
    return dict(net=nav[-1]-1, cagr=nav[-1]**(252/len(returns))-1, vol=returns.std(ddof=1)*np.sqrt(252),
                sharpe=np.sqrt(252)*returns.mean()/max(1e-12,returns.std(ddof=1)),
                mdd=np.min(nav/peak-1))

def bootstrap(a, b, seed=585):
    diff = np.diff(a)/a[:-1] - np.diff(b)/b[:-1]
    n = len(diff)
    rng = np.random.default_rng(seed)
    origin = rng.integers(0, n, size=(4000, (n+9)//10, 1))
    ix = (origin+np.arange(10)) % n
    draws = diff[ix.reshape(4000,-1)[:,:n]].mean(axis=1)*252
    return diff.mean()*252, *np.quantile(draws, [.025, .975])

def tradable_origins(forecasts):
    """Exclude each sleeve's forecast for the liquidation-only open."""
    final_origin = forecasts.groupby(["market", "ticker"])["date"].transform("max")
    return forecasts.loc[forecasts["date"] < final_origin]

def evaluate():
    BUILD.mkdir(exist_ok=True)
    prices, record, contexts = {}, [], []
    for market, assets in MARKETS.items():
        for ticker in assets:
            frame = pd.read_csv(DATA/f"{ticker}.csv", index_col="date", parse_dates=True)
            frame["z"] = signals(frame)
            prices[ticker] = frame
            for t in range(np.searchsorted(frame.index, pd.Timestamp(START))-1, len(frame)-1):
                history = frame["z"].iloc[t-CONTEXT+1:t+1].to_numpy()
                assert len(history)==CONTEXT and np.isfinite(history).all()
                contexts.append(history)
                record.append(dict(market=market, ticker=ticker, date=frame.index[t], z=history[-1],
                                   actual=frame["z"].iloc[t+HORIZON] if t+HORIZON<len(frame) else np.nan,
                                   persistence=history[-1], ar=ar_forecast(history)))
    cache = BUILD/"forecasts.csv"
    if "--reuse" in sys.argv:
        forecasts = pd.read_csv(cache, parse_dates=["date"])
        check = pd.DataFrame(record)
        assert check[["market","ticker","date"]].equals(forecasts[["market","ticker","date"]])
        assert np.allclose(check["z"],forecasts["z"])
    else:
        forecasts = pd.DataFrame(record)
        forecasts[["q10","chronos","q90"]] = model_predict(np.stack(contexts))
        forecasts.to_csv(cache,index=False)
    assert np.isfinite(forecasts[["q10","chronos","q90"]]).all().all()
    summaries, day_nav, asset_rows, intervals, accuracy, thresholds = [], [], [], [], [], []
    for market, assets in MARKETS.items():
        dates = prices[assets[0]].index
        assert all(dates.equals(prices[t].index) for t in assets)
        first = np.searchsorted(dates,pd.Timestamp(START))
        stop = len(dates)-1
        market_forecasts = forecasts[forecasts.market==market]
        for label, part in [("All", market_forecasts.dropna()),
                            ("Entry", market_forecasts[market_forecasts.z<=ENTRY].dropna())]:
            for name in ["persistence","ar","chronos"]:
                accuracy.append(dict(market=market, sample=label, method=name, n=len(part),
                                     mae=(part[name]-part.actual).abs().mean(),
                                     event_accuracy=((part[name]>=part.z+RECOVERY)==
                                                     (part.actual>=part.z+RECOVERY)).mean()))
        market_states, nav_base = {}, {}
        for ticker in assets:
            frame = prices[ticker]
            fc = market_forecasts[market_forecasts.ticker==ticker].set_index("date").reindex(frame.index)
            z = frame.z.to_numpy()
            market_states[ticker] = [positions(z,None,first,stop),
                                     positions(z,fc.ar.to_numpy(),first,stop),
                                     positions(z,fc.chronos.to_numpy(),first,stop),
                                     np.ones(stop-first,dtype=int)]
        for cost_bp in COSTS:
            for method_id, method in enumerate(METHODS):
                curves, exposures, entries = [], [], []
                for ticker in assets:
                    position = market_states[ticker][method_id]
                    nav = combined_nav(prices[ticker].open.iloc[first:].to_numpy(),position,cost_bp/10000)
                    curves.append(nav)
                    exposures.append(position.mean())
                    entries.append(int((np.diff(np.r_[0,position])>0).sum()))
                    if cost_bp==10:
                        asset_rows.append(dict(market=market,ticker=ticker,method=method,exposure=exposures[-1],
                                               entries=entries[-1],**stats(nav)))
                portfolio = np.mean(curves,axis=0)
                summaries.append(dict(market=market, method=method, cost=cost_bp, n=stop-first,
                                      exposure=np.mean(exposures),entries=sum(entries),**stats(portfolio)))
                if cost_bp==10:
                    nav_base[method] = portfolio
                    day_nav.extend(dict(market=market,method=method,date=date,nav=nav)
                                   for date,nav in zip(dates[first:],portfolio))
        for control in ("Rule","AR(1)"):
            mean, low, high = bootstrap(nav_base["Chronos"],nav_base[control])
            intervals.append(dict(market=market,control=control,mean=mean,low=low,high=high))
        trade_origins = tradable_origins(market_forecasts)
        eligible = trade_origins[trade_origins.z<=ENTRY]
        for method, key in (("AR(1)","ar"),("Chronos","chronos")):
            for threshold in (.25,.50,.75,1.0):
                curves = []
                for ticker in assets:
                    frame = prices[ticker]
                    predict = market_forecasts[market_forecasts.ticker==ticker].set_index("date").reindex(frame.index)
                    pos = positions(frame.z.to_numpy(),predict[key].to_numpy(),first,stop,threshold)
                    curves.append(combined_nav(frame.open.iloc[first:].to_numpy(),pos,.001))
                thresholds.append(dict(market=market,method=method,threshold=threshold,n=len(eligible),
                                       pass_rate=(eligible[key]>=eligible.z+threshold).mean(),
                                       net=np.mean(curves,axis=0)[-1]-1))
    for name, rows in (("summary",summaries),("nav",day_nav),("asset_metrics",asset_rows),
                       ("bootstrap",intervals),("accuracy",accuracy),("thresholds",thresholds)):
        pd.DataFrame(rows).to_csv(BUILD/f"{name}.csv",index=False)
    print(pd.DataFrame(summaries).query("cost==10").round(4).to_string(index=False))
    print(pd.DataFrame(accuracy).round(4).to_string(index=False))
    print(pd.DataFrame(intervals).round(4).to_string(index=False))

if __name__ == "__main__":
    if "--prepare" in sys.argv:
        prepare()
    evaluate()
