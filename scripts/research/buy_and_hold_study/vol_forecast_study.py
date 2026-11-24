"""Is the ML volatility forecast a better sizing input than free estimates?

Runs AgonTrade_Bot's `vol_forecast_study` binary (walk-forward ML vol
forecaster + the live composite's decision code) on each coin in
cache/hourly.pkl, cut at 2026-03-31 (only BTC/ETH extend past it), 15 bps per
unit traded (the publication-gate cost).

Decision rule, fixed BEFORE looking at results:
  ML is worth wiring in only if BOTH
  (1) forecast: `ml` or `ml_floor` beats EWMA (not just trailing vol) on QLIKE
      in a clear majority of pooled walk-forward folds (sign test p < 0.05), and
  (2) sizing: replacing trailing vol with it improves the composite's Sharpe or
      max drawdown on a clear majority of coins (sign test p < 0.05).
  Otherwise the answer is "no" — and if EWMA beats trailing, EWMA (free, no
  model) is the better upgrade.

Usage: python vol_forecast_study.py   (build first, in AgonTrade_Bot:
  cargo build --release --bin vol_forecast_study)
Writes results/vol_forecast_folds.csv and results/vol_forecast_sizing.csv.
"""
import json, math, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/target-local/release/vol_forecast_study"
CUT = "2026-03-31 23:00"
EST = ["trailing", "ewma", "ml", "ml_floor"]


def sign_test(wins, n):
    """One-sided binomial p-value of >= wins successes out of n at p=0.5."""
    if n == 0:
        return 1.0
    return sum(math.comb(n, k) for k in range(wins, n + 1)) / 2 ** n


def run(sym, path):
    out = subprocess.run([BIN, path, "15", "24"], capture_output=True, text=True)
    if out.returncode != 0:
        return sym, [], out.stderr.strip().splitlines()[-1:] or ["failed"]
    return sym, [json.loads(l) for l in out.stdout.splitlines() if l.startswith("{")], []


def main():
    d = pd.read_pickle(os.path.join(HERE, "cache", "hourly.pkl"))
    folds, sizing, checks = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for sym in d["c"].columns:
            df = pd.DataFrame({"h": d["h"][sym], "l": d["l"][sym], "c": d["c"][sym], "v": d["qv"][sym]}).loc[:CUT].dropna()
            if len(df) < 2000:
                continue
            df.insert(0, "t", df.index.astype("int64") // 10**6)
            path = os.path.join(tmp, f"{sym}.csv")
            df.to_csv(path, index=False)
            jobs.append((sym, path))
        with ThreadPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as ex:
            for sym, lines, err in ex.map(lambda j: run(*j), jobs):
                if err:
                    print(f"{sym}: skipped ({err[0]})")
                for r in lines:
                    if r["kind"] == "fold":
                        folds.append({"symbol": sym, "fold": r["fold"], "bars": r["bars"],
                                      **{f"qlike_{e}": r["qlike"][e] for e in EST},
                                      **{f"r2_{e}": r["r2"][e] for e in EST}})
                    elif r["kind"] == "sizing":
                        sizing.append({"symbol": sym, "estimator": r["estimator"], **r["report"]})
                    elif r["kind"] == "check":
                        checks.append({"symbol": sym, **r})

    f = pd.DataFrame(folds)
    s = pd.DataFrame(sizing)
    c = pd.DataFrame(checks)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    f.to_csv(os.path.join(HERE, "results", "vol_forecast_folds.csv"), index=False)
    s.to_csv(os.path.join(HERE, "results", "vol_forecast_sizing.csv"), index=False)
    pd.set_option("display.width", 200)

    print(f"\nHarness check: {int(c.mismatches.sum())} mismatches in {int(c.checked.sum())} bars "
          f"(trailing run vs the live composite's targets; must be 0)\n")

    print(f"=== 1. Forecast accuracy: {len(f)} folds over {f.symbol.nunique()} coins (lower QLIKE is better) ===")
    acc = pd.DataFrame({
        "median_qlike": [f[f"qlike_{e}"].median() for e in EST],
        "median_r2": [f[f"r2_{e}"].median() for e in EST],
    }, index=EST)
    print(acc.round(4).to_string())
    for a, b in [("ml", "trailing"), ("ml", "ewma"), ("ml_floor", "ewma"), ("ewma", "trailing")]:
        wins = int((f[f"qlike_{a}"] < f[f"qlike_{b}"]).sum())
        print(f"  {a:>8} beats {b:<8} on QLIKE in {wins}/{len(f)} folds  (sign-test p={sign_test(wins, len(f)):.4f})")

    print(f"\n=== 2. Sizing: default composite, 15 bps, test windows only ===")
    g = s.groupby("estimator")
    summ = pd.DataFrame({
        "coins": g.size(),
        "median_sharpe": g.sharpe.median(),
        "median_cagr": g.cagr.median(),
        "median_maxdd": g.max_drawdown.median(),
        "median_turnover_yr": g.turnover_per_year.median(),
        "median_rebal_yr": g.rebalances_per_year.median(),
        "median_exposure": g.avg_exposure.median(),
        "mean_vol_scale": g.mean_vol_scale.median(),
    }).reindex(EST)
    print(summ.round(3).to_string())
    hold = s[s.estimator == "trailing"][["hold_sharpe", "hold_max_drawdown"]].median()
    print(f"  buy-and-hold over the same windows: median Sharpe {hold.hold_sharpe:.3f}, max drawdown {hold.hold_max_drawdown:.3f}")
    sh = s.pivot(index="symbol", columns="estimator", values="sharpe")
    dd = s.pivot(index="symbol", columns="estimator", values="max_drawdown")
    for e in ["ewma", "ml", "ml_floor"]:
        ws = int((sh[e] > sh.trailing).sum())
        wd = int((dd[e] < dd.trailing).sum())
        print(f"  {e:>8} vs trailing: better Sharpe on {ws}/{len(sh)} coins (p={sign_test(ws, len(sh)):.4f}), "
              f"lower max DD on {wd}/{len(dd)} (p={sign_test(wd, len(dd)):.4f}); "
              f"median ΔSharpe {(sh[e] - sh.trailing).median():+.3f}, median ΔmaxDD {(dd[e] - dd.trailing).median():+.3f}")
    for e in ["ml", "ml_floor"]:
        ws = int((sh[e] > sh.ewma).sum())
        print(f"  {e:>8} vs ewma:     better Sharpe on {ws}/{len(sh)} coins (p={sign_test(ws, len(sh)):.4f})")


if __name__ == "__main__":
    main()
