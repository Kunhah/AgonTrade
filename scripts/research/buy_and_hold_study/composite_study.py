"""Composite strategy vs its members vs buy-and-hold, 35 Binance coins, hourly.

Runs AgonTrade_Bot's `composite_backtest` binary (the same `composite::step`
the live engine calls) on each coin from cache/hourly.pkl, cut at 2026-03-31
(only BTC/ETH extend past it), net of 10 bps per side.

Usage: python composite_study.py   (build the binary first:
  cargo build --release --bin composite_backtest  in AgonTrade_Bot)
Writes results/composite_study.csv and prints a summary.
"""
import json, os, subprocess, tempfile
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/target-local/release/composite_backtest"
CUT = "2026-03-31 23:00"


def main():
    d = pd.read_pickle(os.path.join(HERE, "cache", "hourly.pkl"))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for sym in d["c"].columns:
            df = pd.DataFrame({k: d[k][sym] for k in ("h", "l", "c")}).loc[:CUT].dropna()
            if len(df) < 2000:
                continue
            df.insert(0, "t", df.index.astype("int64") // 10**6)
            path = os.path.join(tmp, f"{sym}.csv")
            df.to_csv(path, index=False)
            out = subprocess.run([BIN, path, "1h", "10"], capture_output=True, text=True, check=True).stdout
            for line in out.splitlines():
                r = json.loads(line)
                rows.append({"symbol": sym, "run": r["name"], **r["report"]})
    res = pd.DataFrame(rows)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    res.to_csv(os.path.join(HERE, "results", "composite_study.csv"), index=False)

    res["beats_hold_return"] = res.total_return > res.hold_total_return
    res["beats_hold_sharpe"] = res.sharpe > res.hold_sharpe
    res["lower_dd"] = res.max_drawdown < res.hold_max_drawdown
    g = res.groupby("run")
    summary = pd.DataFrame({
        "coins": g.size(),
        "median_cagr": g.cagr.median(),
        "median_hold_cagr": g.hold_cagr.median(),
        "median_sharpe": g.sharpe.median(),
        "median_hold_sharpe": g.hold_sharpe.median(),
        "median_maxdd": g.max_drawdown.median(),
        "median_hold_maxdd": g.hold_max_drawdown.median(),
        "beats_hold_return": g.beats_hold_return.sum(),
        "beats_hold_sharpe": g.beats_hold_sharpe.sum(),
        "lower_dd": g.lower_dd.sum(),
        "avg_exposure": g.avg_exposure.median(),
        "rebalances_per_yr": (g.rebalances.median() / (g.bars.median() / 8760)),
    })
    pd.set_option("display.width", 200)
    print(summary.round(3).to_string())

    # Does the combination beat its best single member, coin by coin?
    piv = res.pivot(index="symbol", columns="run", values="sharpe")
    members = [c for c in piv.columns if c != "composite"]
    best = piv[members].max(axis=1)
    print(f"\ncomposite Sharpe >= best single member on {(piv.composite >= best).sum()}/{len(piv)} coins")
    print(f"composite Sharpe >= median member on {(piv.composite >= piv[members].median(axis=1)).sum()}/{len(piv)} coins")


if __name__ == "__main__":
    main()
