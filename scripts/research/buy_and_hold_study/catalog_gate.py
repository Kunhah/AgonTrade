"""Part 3: the publication gate for AgonTrade's catalog presets.

Question: which strategies may be shown to users as "validated"?

Only the trend-gate presets can be replayed here: they're pure functions of hourly
closes, and the bot form pins every preset to 1h bars. The other presets use the
regime classifier or ADX gates, can't be reproduced in this replay, and stay hidden.

Each preset is replayed exactly as the live engine runs it (src/trading/engine.rs,
two-sided trend gate):
  drawdown_shield       400h SMA. Above (close >= SMA): long; below: cash. Size is fixed
                        on entry at min(1, 0.70 / realized vol), using 168h of returns,
                        capped at 100% for spot.
  drawdown_shield_fast  same with a 200h SMA.
  balanced_shield       800h SMA, 100% above / 50% below, rebalanced only on crossings.
Costs are 15 bps per leg. Data is 35 Binance USDT pairs, hourly, up to 2026-03-31.
BTC and ETH also have 2026-04..07, which is reported separately as a small late check.

THE GATE (fixed before running; a preset must pass all three):
  G1  Lower max drawdown than holding the same coin over the full period on >= 75% of coins.
  G2  Lower max drawdown than holding in >= 75% of the coin x fold cells
      (5 contiguous folds per coin).
  G3  Smarter than random timing. Any rule that sits in cash part of the time has smaller
      drawdowns, so being out of the market proves nothing. We shuffle the rule's own in- and
      out-of-market spells (same number of trades, same time invested, same spell lengths,
      same sizes, same costs) 1,000 times per coin. G3 asks whether the preset's average max
      drawdown across coins is lower than random timing produces. The p-value is
      Bonferroni-adjusted for the 3 presets tested and must be < 0.10.
There is no return claim. Section 15 of the doc found no rule beats buy-and-hold on return
after the SPA correction, so a preset that passes is validated as a DRAWDOWN tool only.
"""
import pickle
import numpy as np
import pandas as pd

FEE = 0.0015
END = pd.Timestamp("2026-03-31 23:00")
R = 1000
N_TESTED = 3
PRESETS = {
    "drawdown_shield": dict(ma=400, vol_target=0.70, below=0.0),
    "drawdown_shield_fast": dict(ma=200, vol_target=0.70, below=0.0),
    "balanced_shield": dict(ma=800, vol_target=None, below=0.5),
}
G1_MIN, G2_MIN, G3_MAX = 0.75, 0.75, 0.10


def max_dd(eq):
    return float((1 - eq / np.maximum.accumulate(eq)).max())


def replay(close, ma, vol_target, below):
    """Exact engine replay (fixed units between crossings). Returns equity, above-flags, entry weights."""
    n = len(close)
    sma = pd.Series(close).rolling(ma).mean().values
    lr = np.r_[0.0, np.diff(np.log(close))]
    vol = pd.Series(lr).rolling(168).std().values * np.sqrt(8760)
    start = max(ma, 169) - 1
    cash, units, state = 1.0, 0.0, None
    eq = np.ones(n)
    above_arr = np.zeros(n, bool)
    weight = np.zeros(n)                     # exposure decided at bar t, held over t -> t+1
    for t in range(start, n):
        p = close[t]
        above = p >= sma[t]
        if above != state:                    # crossing (or first sighting)
            if vol_target is not None and above:
                v = vol[t]
                target = min(1.0, max(0.01, vol_target / v)) if v > 0 else vol_target
            else:
                target = 1.0 if above else below
            value = cash + units * p
            want = target * value / p
            delta = want - units
            if delta > 0:
                cost = delta * p * (1 + FEE)
                cash -= cost
            else:
                cash += -delta * p * (1 - FEE)
            units, state = want, above
        eq[t] = cash + units * p
        above_arr[t] = above
        weight[t] = units * p / eq[t]
    return eq[start:], above_arr[start:], weight[start:], start


def spells(above):
    """Run-length encode the above/below state into (start, length, state)."""
    ch = np.flatnonzero(np.diff(above.astype(int))) + 1
    starts = np.r_[0, ch]
    lens = np.diff(np.r_[starts, len(above)])
    return starts, lens, above[starts]


def weight_path_dd(r, w):
    """Approximate path: exposure w[t] earns r[t+1]; |dw| costs FEE. Max drawdown per row."""
    w = np.atleast_2d(w)
    turn = np.abs(np.diff(np.c_[np.zeros((w.shape[0], 1)), w], axis=1))
    g = np.log1p(w[:, :-1] * r[None, 1:]) + np.log1p(-FEE * turn[:, 1:])
    eq = np.exp(np.c_[np.zeros((w.shape[0], 1)), np.cumsum(g, axis=1)])
    return (1 - eq / np.maximum.accumulate(eq, axis=1)).max(1)


def random_timing(close_seg, above, weight, rng):
    """R paths that shuffle the rule's in-trend spells and out-of-trend spells
    among themselves, keeping the alternation and starting state."""
    r = np.r_[0.0, close_seg[1:] / close_seg[:-1] - 1]
    st, ln, sa = spells(above)
    spell_w = weight[st]                                  # size set at the spell's first bar
    up_i, dn_i = np.flatnonzero(sa), np.flatnonzero(~sa)
    W = np.empty((R, len(above)))
    for k in range(R):
        order = np.empty(len(st), int)
        order[sa] = rng.permutation(up_i)
        order[~sa] = rng.permutation(dn_i)
        W[k] = np.repeat(spell_w[order], ln[order])
    # rule and random paths use the same constant-size-per-spell approximation
    return weight_path_dd(r, np.repeat(spell_w, ln)), weight_path_dd(r, W)


def evaluate(C, rng, end=END, placebo=False):
    out = {}
    for name, cfg in PRESETS.items():
        rows, rule_dd, rand_dd = [], [], []
        for sym in C.columns:
            s = C[sym].loc[:end].dropna()
            close = s.values
            if len(close) < cfg["ma"] + 365 * 24:
                continue
            eq, above, w, start = replay(close, **cfg)
            seg = close[start:]
            if placebo:  # sanity check: a preset whose timing is itself random must fail G3
                st, ln, sa = spells(above)
                o = np.empty(len(st), int)
                o[sa], o[~sa] = rng.permutation(np.flatnonzero(sa)), rng.permutation(np.flatnonzero(~sa))
                above = np.repeat(sa[o], ln[o])
                w = np.repeat(w[st][o], ln[o])
            hold = seg / seg[0]
            n = len(seg)
            fb = [(k * n // 5, (k + 1) * n // 5) for k in range(5)]
            folds = [(max_dd(eq[a:b]), max_dd(hold[a:b])) for a, b in fb]
            yrs = n / 8760
            rows.append(dict(sym=sym, dd=max_dd(eq), dd_h=max_dd(hold),
                             cagr=eq[-1] ** (1 / yrs) - 1, cagr_h=hold[-1] ** (1 / yrs) - 1,
                             fold_cut=sum(a < b for a, b in folds),
                             inmkt=float(above.mean()), trades=float(np.abs(np.diff(above.astype(int))).sum() / yrs)))
            a, b = random_timing(seg, above, w, rng)
            rule_dd.append(a[0]); rand_dd.append(b)
        df = pd.DataFrame(rows).set_index("sym")
        rule_mean, rand_mean = np.mean(rule_dd), np.mean(rand_dd, axis=0)
        p_raw = (1 + (rand_mean <= rule_mean).sum()) / (R + 1)
        out[name] = dict(df=df, g1=(df.dd < df.dd_h).mean(), g2=df.fold_cut.sum() / (5 * len(df)),
                         p_raw=p_raw, p_adj=min(1.0, p_raw * N_TESTED),
                         rule_mean=rule_mean, rand_med=float(np.median(rand_mean)))
    return out


def late_check(C):
    """BTC/ETH only: 2026-04-01..2026-07-31, never part of the main sample above."""
    lines = []
    for name, cfg in PRESETS.items():
        for sym in ("BTCUSDT", "ETHUSDT"):
            close = C[sym].dropna().values
            idx = C[sym].dropna().index
            eq, above, w, start = replay(close, **cfg)
            m = idx[start:] > END
            e, h = eq[m] / eq[m][0], close[start:][m] / close[start:][m][0]
            lines.append(f"  {name:22s} {sym:8s} return {e[-1]-1:+6.1%} vs hold {h[-1]-1:+6.1%}   "
                         f"maxDD {max_dd(e):5.1%} vs hold {max_dd(h):5.1%}")
    return lines


def main():
    C = pickle.load(open("cache/hourly.pkl", "rb"))["c"]
    res = evaluate(C, np.random.default_rng(0))
    print("Catalog publication gate - 35 coins, hourly, to 2026-03-31, 15 bps per leg\n")
    print(f"Gate: G1 >= {G1_MIN:.0%} coins lower maxDD | G2 >= {G2_MIN:.0%} folds lower maxDD | "
          f"G3 random-timing p (x{N_TESTED} Bonferroni) < {G3_MAX}\n")
    for name, r in res.items():
        df = r["df"]
        ok = r["g1"] >= G1_MIN and r["g2"] >= G2_MIN and r["p_adj"] < G3_MAX
        print(f"== {name}: {'PASS' if ok else 'FAIL'} ==")
        print(f"  G1 coins with lower maxDD : {(df.dd < df.dd_h).sum()}/{len(df)} = {r['g1']:.0%}")
        print(f"  G2 folds with lower maxDD : {df.fold_cut.sum()}/{5*len(df)} = {r['g2']:.0%}")
        print(f"  G3 avg maxDD {r['rule_mean']:.1%} vs random-timing median {r['rand_med']:.1%}  "
              f"p={r['p_raw']:.3f}  adjusted p={r['p_adj']:.3f}")
        print(f"  Median maxDD {df.dd.median():.1%} vs hold {df.dd_h.median():.1%} | "
              f"median CAGR {df.cagr.median():+.1%} vs hold {df.cagr_h.median():+.1%} | "
              f"beats hold on return in {(df.cagr > df.cagr_h).sum()}/{len(df)} coins")
        print(f"  Time in uptrend {df.inmkt.median():.0%} | crossings per year {df.trades.median():.0f}")
        for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            x = df.loc[s]
            print(f"    {s:8s} CAGR {x.cagr:+6.1%} (hold {x.cagr_h:+6.1%})  maxDD {x.dd:5.1%} (hold {x.dd_h:5.1%})")
        worst = (df.dd - df.dd_h).sort_values().tail(3)
        print("    worst coins (maxDD rule - hold): " + ", ".join(f"{k} {v:+.1%}" for k, v in worst.items()))
        print()
    print("Sanity check - the same presets with their timing randomly shuffled (should NOT pass G3):")
    for name, r in evaluate(C, np.random.default_rng(1), placebo=True).items():
        print(f"  {name:22s} adjusted p={r['p_adj']:.3f}")
    print("\nLate check, BTC/ETH 2026-04-01..2026-07-31 (4 months, informational only):")
    print("\n".join(late_check(C)))


if __name__ == "__main__":
    main()
