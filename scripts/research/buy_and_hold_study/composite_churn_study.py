"""Churn fix + cash leg for the composite bot, 35 Binance coins, hourly, to 2026-03-31.

Question: does the composite's edge survive fees once its two hourly
moving-average members stop whipsawing, and how much does earning a yield on
the idle cash add?

Diagnosis (2026-11-23, before any variant was run): the 200/400-bar MA members
alone trade ~290/~200 times a year; the Donchian and bull-regime members ~10.
So the churn is the MA members flipping on every hourly crossing.

The fix was chosen BEFORE seeing results, on principle, not tuned:
  confirm_days = 2 on both MA members -- Hui & Chan's 2-3 day confirmation
  wait (which improved 32/41 rules in our SPA study) and the same 2 days the
  bull-regime member already uses as its hysteresis.
3 days is reported as a sensitivity check only. Nothing else is changed
(vol target, band, other members stay at CompositeConfig::default()).

Cash yield 3%/yr is an ASSUMPTION: it is roughly what a permanent BTC+ETH
cash-and-carry earned 2022-26 (profit_gate.py, a descriptive post-hoc figure),
and close to stablecoin savings rates. The live engine does NOT earn it today.

Usage: build the binary first (in AgonTrade_Bot):
  cargo build --release --bin composite_backtest
then: python composite_churn_study.py
Writes results/composite_churn_study.csv and results/composite_churn_study_out.txt.
"""
import copy, io, json, os, subprocess, tempfile, contextlib
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/target-local/release/composite_backtest"
CUT = "2026-03-31 23:00"
FEE_BPS = "10"
CASH_YIELD = 0.03

DEFAULT = {
    "members": [
        {"kind": "trend_ma", "bars": 400},
        {"kind": "trend_ma", "bars": 200},
        {"kind": "regime_bull", "window_bars": 84, "adx_trending": 24.0, "vol_high": 0.85, "hysteresis_days": 2},
        {"kind": "donchian", "entry_period": 480, "exit_period": 240},
    ],
    "target_annualized_vol": 0.70,
    "vol_lookback_bars": 168,
    "rebalance_band": 0.10,
    "max_weight": 1.0,
}


def confirmed(days):
    c = copy.deepcopy(DEFAULT)
    for m in c["members"]:
        if m["kind"] == "trend_ma":
            m["confirm_days"] = days
    return c


VARIANTS = {
    "default": DEFAULT,
    "confirm_2d": confirmed(2),       # the pre-registered fix
    "confirm_3d (sensitivity)": confirmed(3),
}


def run_all():
    d = pd.read_pickle(os.path.join(HERE, "cache", "hourly.pkl"))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        cfg_paths = {}
        for name, cfg in VARIANTS.items():
            p = os.path.join(tmp, f"{len(cfg_paths)}.json")
            json.dump(cfg, open(p, "w"))
            cfg_paths[name] = p
        for sym in d["c"].columns:
            df = pd.DataFrame({k: d[k][sym] for k in ("h", "l", "c")}).loc[:CUT].dropna()
            if len(df) < 2000:
                continue
            df.insert(0, "t", df.index.astype("int64") // 10**6)
            path = os.path.join(tmp, "bars.csv")
            df.to_csv(path, index=False)
            for name, cp in cfg_paths.items():
                for cy in (0.0, CASH_YIELD):
                    out = subprocess.run([BIN, path, "1h", FEE_BPS, cp, str(cy)],
                                         capture_output=True, text=True, check=True).stdout
                    r = json.loads(out.splitlines()[0])["report"]
                    rows.append({"symbol": sym, "variant": name, "cash_yield": cy, **r})
    return pd.DataFrame(rows)


def summarize(res):
    res = res.copy()
    yrs = res.bars / 8760
    res["turnover_yr"] = res.turnover / yrs
    res["rebalances_yr"] = res.rebalances / yrs
    res["calmar"] = res.cagr / res.max_drawdown
    res["hold_calmar"] = res.hold_cagr / res.hold_max_drawdown
    res["beats_hold_cagr"] = res.cagr > res.hold_cagr
    res["beats_hold_sharpe"] = res.sharpe > res.hold_sharpe
    res["beats_hold_calmar"] = res.calmar > res.hold_calmar
    res["lower_dd"] = res.max_drawdown < res.hold_max_drawdown
    g = res.groupby(["variant", "cash_yield"], sort=False)
    s = pd.DataFrame({
        "coins": g.size(),
        "turnover/yr": g.turnover_yr.median(),
        "trades/yr": g.rebalances_yr.median(),
        "exposure": g.avg_exposure.median(),
        "cagr": g.cagr.median(),
        "hold_cagr": g.hold_cagr.median(),
        "sharpe": g.sharpe.median(),
        "hold_sharpe": g.hold_sharpe.median(),
        "maxdd": g.max_drawdown.median(),
        "hold_maxdd": g.hold_max_drawdown.median(),
        "calmar": g.calmar.median(),
        "hold_calmar": g.hold_calmar.median(),
        ">hold cagr": g.beats_hold_cagr.sum(),
        ">hold sharpe": g.beats_hold_sharpe.sum(),
        ">hold calmar": g.beats_hold_calmar.sum(),
        "lower dd": g.lower_dd.sum(),
    })
    pd.set_option("display.width", 250)
    print(s.round(3).to_string())

    # Paired, coin by coin: what did the fix and the cash leg each change?
    piv = res.pivot_table(index="symbol", columns=["variant", "cash_yield"], values="sharpe")
    base = piv[("default", 0.0)]
    print("\nPaired Sharpe change vs default (no cash yield), coin by coin:")
    for col in piv.columns:
        if col == ("default", 0.0):
            continue
        diff = piv[col] - base
        print(f"  {col[0]:<26} cash {col[1]:.0%}: median {diff.median():+.3f}, "
              f"better on {(diff > 0).sum()}/{len(diff)} coins")
    print("\nCaveats: in-sample (same 2022-07..2026-03 data the default was studied on); the 35-coin "
          "list is today's Binance survivors; the cash yield is an assumption, not live behaviour; "
          "this is not a gate run and claims nothing about beating buy-and-hold.")


def main():
    res = run_all()
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    res.to_csv(os.path.join(HERE, "results", "composite_churn_study.csv"), index=False)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        summarize(res)
    print(buf.getvalue())
    open(os.path.join(HERE, "results", "composite_churn_study_out.txt"), "w").write(buf.getvalue())


if __name__ == "__main__":
    main()
