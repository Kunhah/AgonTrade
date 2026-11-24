"""Part 3, round 2: the composite bot, grid bot, and other candidates through the same gate.

Candidates (each runs its live decision code):
  composite          the composite bot type (trading/composite.rs, default config): the average vote of
                     a 400h trend, a 200h trend, the Trend-Participation bull-regime rule and a 480/240h
                     Donchian breakout, scaled to 70% annual volatility, with a 10% rebalance band.
  bull_regime        the Trend-Participation rule on its own (a one-member composite, same vol target)
  donchian_480_240   the long-only Donchian breakout on its own (a one-member composite)
  grid_10/20/40      the spot grid bot (trading/grid.rs via the grid_backtest binary): static ±10/20/40%
                     geometric grid of 21 lines, liquidated and restarted when price leaves the band.
                     Uses daily bars with intrabar fills.
Reference rows (already decided in round 1): buy & hold, Drawdown Shield, Balanced Shield, and the
composite's two trend members on their own.

Costs: 15 bps per unit traded for the hourly strategies. For the grid: 10 bps maker on every fill
(Binance spot base rate; the binary's own default of 1 bp is too kind), plus the binary's fixed
5 bps taker fee on each breach liquidation.
Data: the same 35 coins, from 800h after each coin's first 2022 bar to 2026-03-31. Every row of a
coin uses identical dates.

THE GATE is unchanged from round 1 (G1 >= 75% coins, G2 >= 75% folds, G3 adjusted p < 0.10), with one
adaptation: these strategies hold variable position sizes, so G3 uses a circular-shift null. The
strategy's own exposure path (with its costs) slides to a random start point relative to prices,
1,000 times. That keeps every trade and position size and destroys only the timing. The Bonferroni
count is now 9: 3 presets from round 1 plus the 6 candidates here.
"""
import os, json, subprocess, tempfile, pickle
import numpy as np
import pandas as pd
from catalog_gate import replay, max_dd

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot"
PATHS_BIN = f"{BOT}/target-local/release/strategy_paths"
GRID_BIN = f"{BOT}/target-local/release/grid_backtest"
END = pd.Timestamp("2026-03-31 23:00")
FEE_BPS = 15
GRID_MAKER_BPS = 10
R = 1000
N_TESTED = 9
WARM = 800
CANDIDATES = ["composite", "bull_regime", "donchian_480_240", "grid_10", "grid_20", "grid_40"]
G1_MIN, G2_MIN, G3_MAX = 0.75, 0.75, 0.10
RENAME = {"composite": "composite", "bull_regime": "bull_regime", "Donchian_480_240": "donchian_480_240",
          "400-bar_trend": "trend_400_member", "200-bar_trend": "trend_200_member"}


def build_paths(C, H, L, work):
    """Hourly strategy paths from the Rust binary, one directory per coin."""
    for sym in C.columns:
        out = os.path.join(work, "hourly", sym)
        if os.path.exists(os.path.join(out, "composite.csv")):
            continue
        df = pd.DataFrame({"h": H[sym], "l": L[sym], "c": C[sym]}).loc[:END].dropna()
        df.insert(0, "t", df.index.astype("int64") // 10**6)
        csv = os.path.join(work, f"{sym}.csv")
        df.to_csv(csv, index=False)
        subprocess.run([PATHS_BIN, csv, str(FEE_BPS), out], check=True)
    gdir = os.path.join(work, "grid")
    if not os.path.isdir(gdir):
        subprocess.run([GRID_BIN, *C.columns, "--maker-fee-bps", str(GRID_MAKER_BPS), "--emit-paths", gdir],
                       check=True, cwd=BOT, stdout=subprocess.DEVNULL)


def stats(r, ppy):
    eq = np.cumprod(1 + r)
    yrs = len(r) / ppy
    sd = r.std()
    return dict(cagr=eq[-1] ** (1 / yrs) - 1, sharpe=r.mean() / sd * np.sqrt(ppy) if sd > 0 else 0.0,
                dd=max_dd(np.r_[1.0, eq]))


def folds_cut(r, h):
    n = len(r)
    fb = [(k * n // 5, (k + 1) * n // 5) for k in range(5)]
    return sum(max_dd(np.r_[1, np.cumprod(1 + r[a:b])]) < max_dd(np.r_[1, np.cumprod(1 + h[a:b])]) for a, b in fb)


def shift_null(w_prev, h, cost, rng, min_gap):
    """Average-free building block: max drawdown of the rule (row 0) and R circular shifts."""
    n = len(h)
    rule = w_prev * h - cost
    out = [max_dd(np.r_[1, np.cumprod(1 + rule)])]
    offs = rng.integers(min_gap, n - min_gap, R)
    for chunk in np.array_split(offs, 4):
        idx = (np.arange(n)[None, :] + chunk[:, None]) % n
        rr = w_prev[idx] * h[None, :] - cost[idx]
        eq = np.cumprod(1 + rr, axis=1)
        eq = np.c_[np.ones(len(chunk)), eq]
        out.extend((1 - eq / np.maximum.accumulate(eq, axis=1)).max(1))
    return np.array(out)


def load_coin(sym, work, C):
    """All strategies of one coin on a common window. Returns {name: dict(r, h, w_prev, cost, ppy, t)}."""
    hdir = os.path.join(work, "hourly", sym)
    close = C[sym].loc[:END].dropna()
    start = close.index[0] + pd.Timedelta(hours=WARM)
    if close.index[-1] - start < pd.Timedelta(days=365):
        return None
    out = {}
    for f in os.listdir(hdir):
        name = RENAME.get(f[:-4].replace("-", "-"), f[:-4])
        p = pd.read_csv(os.path.join(hdir, f))
        p.index = pd.to_datetime(p.t, unit="ms")
        p = p.loc[start:]
        w_prev = np.r_[0.0, p.w.values[:-1]]
        h, r = p.hold.values, p.r.values
        out[name] = dict(r=r, h=h, w_prev=w_prev, cost=w_prev * h - r, ppy=8760, t=p.index)
    # round-1 shields replayed on the same window
    cv = close.values
    for name, cfg in (("drawdown_shield", dict(ma=400, vol_target=0.70, below=0.0)),
                      ("balanced_shield", dict(ma=800, vol_target=None, below=0.5))):
        eq, above, w, s0 = replay(cv, **cfg)
        ser = pd.Series(eq, index=close.index[s0:]).loc[start:]
        r = ser.pct_change().fillna(0).values
        hh = close.loc[start:].pct_change().fillna(0).values
        out[name] = dict(r=r, h=hh, ppy=8760, t=ser.index)
    hh = close.loc[start:].pct_change().fillna(0).values
    out["buy_and_hold"] = dict(r=hh, h=hh, ppy=8760, t=close.loc[start:].index)
    # grid (daily) on the same calendar window
    for wd in (10, 20, 40):
        g = pd.read_csv(os.path.join(work, "grid", f"{sym}_w{wd}.csv"))
        t = g.t.where(g.t < 1e14, g.t // 1000)
        g.index = pd.to_datetime(t, unit="ms")
        g = g.loc[start.normalize() + pd.Timedelta(days=1):END]
        r = g.equity.pct_change().fillna(0).values
        h = g.close.pct_change().fillna(0).values
        w_prev = np.r_[0.0, g.weight.values[:-1]]
        out[f"grid_{wd}"] = dict(r=r, h=h, w_prev=w_prev, cost=np.zeros(len(r)), ppy=365, t=g.index)
    return out


def main():
    d = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))
    C, H, L = d["c"], d["h"], d["l"]
    work = os.path.join(HERE, "cache", "round2_paths")
    os.makedirs(work, exist_ok=True)
    build_paths(C, H, L, work)

    rng = np.random.default_rng(0)
    rows, g3 = [], {c: [] for c in CANDIDATES}
    daily = {}
    for sym in C.columns:
        coin = load_coin(sym, work, C)
        if coin is None:
            continue
        for name, x in coin.items():
            s, sh = stats(x["r"], x["ppy"]), stats(x["h"], x["ppy"])
            rows.append(dict(sym=sym, strategy=name, cagr=s["cagr"], sharpe=s["sharpe"], dd=s["dd"],
                             cagr_h=sh["cagr"], sharpe_h=sh["sharpe"], dd_h=sh["dd"],
                             fold_cut=folds_cut(x["r"], x["h"]),
                             exposure=float(np.mean(x["w_prev"])) if "w_prev" in x else np.nan))
            daily.setdefault(name, {})[sym] = (pd.Series(np.log1p(x["r"]), index=x["t"])
                                               .resample("D").sum().pipe(np.expm1))
            if name in CANDIDATES:
                gap = 30 * (24 if x["ppy"] == 8760 else 1)
                g3[name].append(shift_null(x["w_prev"], x["h"], x["cost"], rng, gap))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(HERE, "results", "catalog_gate_round2.csv"), index=False)

    order = ["buy_and_hold", "drawdown_shield", "balanced_shield", "composite", "trend_400_member",
             "trend_200_member", "bull_regime", "donchian_480_240", "grid_10", "grid_20", "grid_40"]
    print("Round 2 - 35 coins, same dates per coin, to 2026-03-31\n")
    print(f"{'strategy':18s} {'med CAGR':>9s} {'med Sharpe':>10s} {'med maxDD':>9s} {'G1 coins':>9s} "
          f"{'G2 folds':>9s} {'beats B&H ret':>13s} {'beats B&H Sharpe':>16s} {'exposure':>8s}  G3 adj p   verdict")
    summary = {}
    for name in order:
        x = df[df.strategy == name]
        g1 = (x.dd < x.dd_h).mean()
        g2 = x.fold_cut.sum() / (5 * len(x))
        p_adj, verdict = None, "reference"
        if name in CANDIDATES:
            M = np.array([v for v in g3[name]])      # (coins, R+1)
            mean_dd = M.mean(0)
            p_raw = (1 + (mean_dd[1:] <= mean_dd[0]).sum()) / (R + 1)
            p_adj = min(1.0, p_raw * N_TESTED)
            ok = g1 >= G1_MIN and g2 >= G2_MIN and p_adj < G3_MAX
            verdict = "PASS" if ok else "FAIL (" + ", ".join(
                k for k, bad in (("G1", g1 < G1_MIN), ("G2", g2 < G2_MIN), ("G3", p_adj >= G3_MAX)) if bad) + ")"
        summary[name] = dict(cagr=x.cagr.median(), sharpe=x.sharpe.median(), dd=x.dd.median(),
                             g1=g1, g2=g2, beats_ret=int((x.cagr > x.cagr_h).sum()),
                             beats_sharpe=int((x.sharpe > x.sharpe_h).sum()), coins=len(x),
                             exposure=x.exposure.median(), p_adj=p_adj, verdict=verdict,
                             btc=x[x.sym == "BTCUSDT"][["cagr", "sharpe", "dd", "cagr_h", "dd_h"]].iloc[0].to_dict())
        pstr = f"{p_adj:7.3f}" if p_adj is not None else "      -"
        print(f"{name:18s} {x.cagr.median():+9.1%} {x.sharpe.median():10.2f} {x.dd.median():9.1%} "
              f"{(x.dd < x.dd_h).sum():4d}/{len(x):<4d} {x.fold_cut.sum():4d}/{5*len(x):<4d} "
              f"{(x.cagr > x.cagr_h).sum():8d}/{len(x):<4d} {(x.sharpe > x.sharpe_h).sum():11d}/{len(x):<4d} "
              f"{x.exposure.median():8.0%}  {pstr}   {verdict}")
    print("\nBTC only (CAGR / Sharpe / maxDD; hold: CAGR / maxDD):")
    for name in order:
        b = summary[name]["btc"]
        print(f"  {name:18s} {b['cagr']:+7.1%}  {b['sharpe']:5.2f}  {b['dd']:6.1%}   hold {b['cagr_h']:+7.1%} {b['dd_h']:6.1%}")

    # Equal-weight 35-coin portfolio of each strategy (daily) for the comparison page.
    curves = {}
    for name in order:
        P = pd.DataFrame(daily[name]).loc[:END.normalize()]
        ew = P.mean(axis=1).fillna(0)
        eq = (1 + ew).cumprod()
        curves[name] = dict(dates=[t.strftime("%Y-%m-%d") for t in eq.index[::3]],
                            equity=[round(v, 4) for v in eq.values[::3]],
                            cagr=float(eq.iloc[-1] ** (365 / len(eq)) - 1), dd=max_dd(np.r_[1, eq.values]))
        b = daily[name]["BTCUSDT"].loc[:END.normalize()]
        be = (1 + b).cumprod()
        curves[name]["btc_dates"] = [t.strftime("%Y-%m-%d") for t in be.index[::3]]
        curves[name]["btc_equity"] = [round(v, 4) for v in be.values[::3]]
    json.dump(dict(summary=summary, curves=curves), open(os.path.join(HERE, "results", "catalog_gate_round2.json"), "w"),
              default=float)
    print("\nEqual-weight 35-coin portfolio (rebalanced daily): CAGR / maxDD")
    for name in order:
        print(f"  {name:18s} {curves[name]['cagr']:+7.1%}  {curves[name]['dd']:6.1%}")


if __name__ == "__main__":
    main()
