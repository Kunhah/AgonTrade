"""Part 3, round 3: daily-close trend rules (the Part 1 winners) through the publication gate.

Why: Part 1 found "BTC above its 50/100/200-day average, else cash" made 22-31% a year against 10.5%
for holding BTC. The live Drawdown Shield is a different rule: an hourly check against a 400-hour
(~17-day) average. That flips about 186 times a year, and the costs eat the result. This round tests
the Part 1 rules on all 35 coins, as a daily-bar bot would run them.

Candidates (fixed before running): daily close vs SMA of N daily closes, N in {50, 100, 200}, each
  wait=0  switch on the first close across the average, or
  wait=2  switch only once the new side has held for 2 consecutive closes (Hui & Chan; doc section 15.6)
Fully invested above the average, cash below. Fixed units between switches. 15 bps per leg. The
decision at a daily close is held over the next day.
Data: the same 35 coins, from 200 days after each coin's first 2022 bar (so every candidate has its
average) to 2026-03-31. BTC/ETH 2026-04..07 is reported separately as a late check.

THE GATE is unchanged: G1 >= 75% coins with a smaller worst loss than holding, G2 >= 75% of coin x
fold cells, G3 the round-1 random-timing spell shuffle with Bonferroni-adjusted p < 0.10. The
Bonferroni count is now 15: 3 (round 1) + 6 (round 2) + 6 (here).
"""
import pickle
import numpy as np
import pandas as pd
import catalog_gate as cg
from catalog_gate import max_dd, random_timing

END = pd.Timestamp("2026-03-31")
FEE = 0.0015
N_TESTED = 15
WARM_DAYS = 200
CANDS = {f"daily_ma{n}_wait{w}": (n, w) for n in (50, 100, 200) for w in (0, 2)}
G1_MIN, G2_MIN, G3_MAX = 0.75, 0.75, 0.10
cg.FEE = FEE  # random_timing / weight_path_dd charge this per unit traded


def signal(close, n, wait):
    """True = in the market, decided at each close. With wait=k, a flip needs k closes on the new side."""
    sma = pd.Series(close).rolling(n).mean().values
    raw = close >= sma
    state = np.zeros(len(close), bool)
    cur, run = False, 0
    for t in range(len(close)):
        if np.isnan(sma[t]):
            state[t] = False
            continue
        if raw[t] != cur:
            run += 1
            if run >= max(wait, 1):
                cur, run = raw[t], 0
        else:
            run = 0
        state[t] = cur
    return state


def replay(close, state):
    """Exact path: fixed units bought/sold at the decision close, 15 bps per leg."""
    cash, units = 1.0, 0.0
    eq = np.empty(len(close))
    w = np.zeros(len(close))
    for t, p in enumerate(close):
        if state[t] and units == 0.0:
            units = cash / (p * (1 + FEE)); cash = 0.0
        elif not state[t] and units > 0.0:
            cash = units * p * (1 - FEE); units = 0.0
        eq[t] = cash + units * p
        w[t] = units * p / eq[t]
    return eq, w


def evaluate(D, end=END):
    res = {}
    rng = np.random.default_rng(0)
    for name, (n, wait) in CANDS.items():
        rows, rule_dd, rand_dd = [], [], []
        for sym in D.columns:
            s = D[sym].dropna()
            s = s.loc[s.index[0] + pd.Timedelta(days=WARM_DAYS):end] if len(s) > WARM_DAYS else s.iloc[:0]
            full = D[sym].dropna().loc[:end]
            if len(s) < 365:
                continue
            st_full = signal(full.values, n, wait)
            k0 = full.index.get_loc(s.index[0])
            close, state = full.values[k0:], st_full[k0:]
            eq, w = replay(close, state)
            hold = close / close[0]
            m = len(close)
            fb = [(k * m // 5, (k + 1) * m // 5) for k in range(5)]
            yrs = m / 365
            r = np.r_[0, eq[1:] / eq[:-1] - 1]
            rh = np.r_[0, hold[1:] / hold[:-1] - 1]
            rows.append(dict(sym=sym, dd=max_dd(eq), dd_h=max_dd(hold),
                             cagr=eq[-1] ** (1 / yrs) - 1, cagr_h=hold[-1] ** (1 / yrs) - 1,
                             sharpe=r.mean() / r.std() * np.sqrt(365), sharpe_h=rh.mean() / rh.std() * np.sqrt(365),
                             fold_cut=sum(max_dd(eq[a:b]) < max_dd(hold[a:b]) for a, b in fb),
                             inmkt=float(state.mean()), switches=float(np.abs(np.diff(state.astype(int))).sum() / yrs)))
            a, b = random_timing(close, state, w, rng)
            rule_dd.append(a[0]); rand_dd.append(b)
        df = pd.DataFrame(rows).set_index("sym")
        rm, rnd = np.mean(rule_dd), np.mean(rand_dd, axis=0)
        p_raw = (1 + (rnd <= rm).sum()) / (cg.R + 1)
        res[name] = dict(df=df, g1=(df.dd < df.dd_h).mean(), g2=df.fold_cut.sum() / (5 * len(df)),
                         p_raw=p_raw, p_adj=min(1.0, p_raw * N_TESTED), rule=rm, rand=float(np.median(rnd)))
    return res


def main():
    H = pickle.load(open("cache/hourly.pkl", "rb"))["c"]
    D = H.resample("D").last()
    res = evaluate(D)
    print("Round 3 - daily-close trend rules, 35 coins, to 2026-03-31, 15 bps per leg\n")
    print(f"{'rule':20s} {'G1 coins':>9s} {'G2 folds':>9s} {'G3 adj p':>9s} {'med CAGR':>9s} {'hold':>7s} "
          f"{'med Sharpe':>10s} {'hold':>5s} {'med maxDD':>9s} {'hold':>6s} {'beats ret':>9s} {'beats Shp':>9s} "
          f"{'in mkt':>6s} {'sw/yr':>5s}  verdict")
    for name, r in res.items():
        df = r["df"]
        ok = r["g1"] >= G1_MIN and r["g2"] >= G2_MIN and r["p_adj"] < G3_MAX
        why = ", ".join(k for k, bad in (("G1", r["g1"] < G1_MIN), ("G2", r["g2"] < G2_MIN), ("G3", r["p_adj"] >= G3_MAX)) if bad)
        print(f"{name:20s} {(df.dd < df.dd_h).sum():4d}/{len(df):<4d} {df.fold_cut.sum():4d}/{5*len(df):<4d} {r['p_adj']:9.3f} "
              f"{df.cagr.median():+9.1%} {df.cagr_h.median():+7.1%} {df.sharpe.median():10.2f} {df.sharpe_h.median():5.2f} "
              f"{df.dd.median():9.1%} {df.dd_h.median():6.1%} {(df.cagr > df.cagr_h).sum():5d}/{len(df):<3d} "
              f"{(df.sharpe > df.sharpe_h).sum():5d}/{len(df):<3d} {df.inmkt.median():6.0%} {df.switches.median():5.0f}  "
              f"{'PASS' if ok else 'FAIL (' + why + ')'}")
    print("\nBTC and ETH (CAGR / maxDD; hold CAGR / maxDD):")
    for name, r in res.items():
        b, e = r["df"].loc["BTCUSDT"], r["df"].loc["ETHUSDT"]
        print(f"  {name:20s} BTC {b.cagr:+6.1%} / {b.dd:5.1%} (hold {b.cagr_h:+6.1%} / {b.dd_h:5.1%})   "
              f"ETH {e.cagr:+6.1%} / {e.dd:5.1%} (hold {e.cagr_h:+6.1%} / {e.dd_h:5.1%})")
    print("\nCoins where the rule beat holding on return (count of 35) is inflated by the falling altcoin basket;")
    print("BTC is the honest return check.")
    print("\nSanity check: random-timing placebo (shuffled spells of each rule) should FAIL G3:")
    real = cg.random_timing
    rng = np.random.default_rng(1)

    def placebo(close, state, w, _rng):
        st, ln, sa = cg.spells(state)
        o = np.empty(len(st), int)
        o[sa], o[~sa] = rng.permutation(np.flatnonzero(sa)), rng.permutation(np.flatnonzero(~sa))
        return real(close, np.repeat(sa[o], ln[o]), np.repeat(w[st][o], ln[o]), _rng)
    globals()["random_timing"] = placebo
    for name, r in evaluate(D).items():
        print(f"  {name:20s} adjusted p={r['p_adj']:.3f}")
    globals()["random_timing"] = real
    print("\nLate check, 2026-04-01..2026-07-31 (4 months, informational):")
    for name, (n, wait) in CANDS.items():
        for sym in ("BTCUSDT", "ETHUSDT"):
            full = D[sym].dropna()
            st = signal(full.values, n, wait)
            m = full.index > END
            eq, _ = replay(full.values[m], st[m])
            h = full.values[m] / full.values[m][0]
            print(f"  {name:20s} {sym:8s} return {eq[-1]-1:+6.1%} vs hold {h[-1]-1:+6.1%}  maxDD {max_dd(eq):5.1%} vs {max_dd(h):5.1%}")


if __name__ == "__main__":
    main()
