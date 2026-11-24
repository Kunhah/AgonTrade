"""Part 5: all 41 strategies from "Is Buy and Hold Really the Best Strategy in Crypto?" (DEANDREE, Aug 2020;
also published on Hackernoon), replayed on data AFTER publication (2022-01..2026-03, 35 Binance coins).

The article tested 2017-2020. Its rules were fixed before our data existed, so this is a clean
out-of-sample test (like section 13.2 for Dichtl). Setup from the article: long only, 0.10% commission
per trade, 100% of balance, entry on the condition and exit on the reverse, no stops. 60-minute
candles, except Supertrend on daily candles. Periods are in days (1d = 24 hourly bars).

The 41 rules:
  MA crossover (5d fast / 40d slow) x 9 MA types        long while fast > slow
  Price vs MA (30d) x 9 MA types                        long while close > MA
  MA slope (20d MA, 1d slope) x 9 MA types              long while MA(t) > MA(t - 1 day)
  Supertrend (ATR 5d, daily bars) x mult 1.5/2/2.5      long while close is above the Supertrend line
  Bollinger breakout (3d/5d, 2 sd) x EMA/LRC/SuperSmoother middle line
        enter when close > upper band, exit when close < lower band
        (the article doesn't state the exit; this is the mirror of the entry)
  High/low breakout 5d/10d                              enter above the prior N-day high, exit below the prior N-day low
  Regression slope 5d/10d/15d (log-price regression)    long while slope > 0
MA types: EMA, LRC (linear-regression value), HMA, WMA, KAMA (10/2/30-style with period N),
Ehlers SuperSmoother, WVMA (quote-volume weighted), TEMA, ZLEMA.

Outputs:
 1. The article's own view: average total return across coins vs buy-and-hold, per date range.
 2. The data-snooping test: Hansen SPA on the equal-weight basket and on BTC, family of 41.
 3. The publication gate (drawdown tool): G1/G2, then G3 for the rules that pass both,
    with the Bonferroni count raised to 15 + 41 = 56.
 4. "When it profits" buckets for the conditions dataset (results/deandree_conditions.json).
"""
import json, os, pickle
import numpy as np
import pandas as pd
from scipy.signal import lfilter
from spa import spa_both
import catalog_gate as cg

HERE = os.path.dirname(os.path.abspath(__file__))
FEE = 0.0010
END = pd.Timestamp("2026-03-31 23:00")
D1 = 24
MAS = ["EMA", "LRC", "HMA", "WMA", "KAMA", "SuperSmoother", "WVMA", "TEMA", "ZLEMA"]
N_PRIOR, N_HERE = 15, 41


# ---------------- moving averages (period n in bars) ----------------
def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    return pd.Series(x).rolling(n).apply(lambda a: np.dot(a, w) / w.sum(), raw=True).values if n <= 50 else _wma_fast(x, n)


def _wma_fast(x, n):
    # WMA via cumulative sums: sum_{k=0}^{n-1} (n-k) x_{t-k}
    x = np.asarray(x, float)
    c1 = np.cumsum(np.r_[0, x])
    c2 = np.cumsum(np.r_[0, x * np.arange(len(x))])
    t = np.arange(len(x))
    s1 = c1[t + 1] - c1[np.maximum(t + 1 - n, 0)]
    s2 = c2[t + 1] - c2[np.maximum(t + 1 - n, 0)]
    out = (s2 - (t - n) * s1) / (n * (n + 1) / 2)
    out[:n - 1] = np.nan
    return out


def lrc(x, n):
    """Linear-regression curve: fitted value at the window's last bar."""
    x = np.asarray(x, float)
    s = pd.Series(x)
    t = pd.Series(np.arange(len(x), dtype=float))
    mx, mt = s.rolling(n).mean(), t.rolling(n).mean()
    cov = (s * t).rolling(n).mean() - mx * mt
    var = (t * t).rolling(n).mean() - mt * mt
    b = cov / var
    return (mx + b * (t - mt)).values


def hma(x, n):
    h = 2 * _wma_fast(x, max(n // 2, 1)) - _wma_fast(x, n)
    h = np.where(np.isnan(h), 0, h)
    out = _wma_fast(h, max(int(np.sqrt(n)), 1))
    out[:n + int(np.sqrt(n))] = np.nan
    return out


def kama(x, n, fast=2, slow=30):
    x = np.asarray(x, float)
    ch = np.abs(x - np.r_[np.full(n, np.nan), x[:-n]])
    vol = pd.Series(np.abs(np.diff(x, prepend=x[0]))).rolling(n).sum().values
    er = np.where(vol > 0, ch / vol, 0)
    sc = (er * (2 / (fast + 1) - 2 / (slow + 1)) + 2 / (slow + 1)) ** 2
    out = np.full(len(x), np.nan)
    if len(x) <= n:
        return out
    out[n] = x[n]
    for i in range(n + 1, len(x)):
        out[i] = out[i - 1] + sc[i] * (x[i] - out[i - 1])
    return out


def supersmoother(x, n):
    a = np.exp(-1.414 * np.pi / n)
    b = 2 * a * np.cos(1.414 * np.pi / n)
    c2, c3 = b, -a * a
    c1 = 1 - c2 - c3
    y = lfilter([c1 / 2, c1 / 2], [1, -c2, -c3], np.asarray(x, float) - x[0]) + x[0]
    y[:n] = np.nan
    return y


def wvma(x, v, n):
    num = pd.Series(np.asarray(x) * v).rolling(n).sum()
    den = pd.Series(v).rolling(n).sum()
    return (num / den).values


def tema(x, n):
    e1 = ema(x, n); e2 = ema(e1, n); e3 = ema(e2, n)
    out = 3 * e1 - 3 * e2 + e3
    out[:3 * n] = np.nan
    return out


def zlema(x, n):
    lag = (n - 1) // 2
    x = np.asarray(x, float)
    adj = 2 * x - np.r_[np.full(lag, x[0]), x[:-lag]] if lag > 0 else x
    out = ema(adj, n)
    out[:n] = np.nan
    return out


def ma(kind, x, v, n):
    f = {"EMA": lambda: _nanhead(ema(x, n), n), "LRC": lambda: lrc(x, n), "HMA": lambda: hma(x, n),
         "WMA": lambda: _wma_fast(x, n), "KAMA": lambda: kama(x, n), "SuperSmoother": lambda: supersmoother(x, n),
         "WVMA": lambda: wvma(x, v, n), "TEMA": lambda: tema(x, n), "ZLEMA": lambda: zlema(x, n)}
    return f[kind]()


def _nanhead(a, n):
    a = a.copy(); a[:n] = np.nan
    return a


# ---------------- rules -> position (1 long / 0 cash), decided at bar close ----------------
def hold_state(enter, exit_):
    """Enter on `enter`, stay until `exit_` (stateful breakout rules)."""
    st = np.zeros(len(enter), bool); cur = False
    for i in range(len(enter)):
        if not cur and enter[i]:
            cur = True
        elif cur and exit_[i]:
            cur = False
        st[i] = cur
    return st


def hourly_rules(c, v):
    R = {}
    for k in MAS:
        f, s = ma(k, c, v, 5 * D1), ma(k, c, v, 40 * D1)
        R[f"xma_5d40d_{k}"] = np.where(np.isnan(s) | np.isnan(f), False, f > s)
        m = ma(k, c, v, 30 * D1)
        R[f"price_over_ma30d_{k}"] = np.where(np.isnan(m), False, c > m)
        m = ma(k, c, v, 20 * D1)
        prev = np.r_[np.full(D1, np.nan), m[:-D1]]
        R[f"ma20d_slope_{k}"] = np.where(np.isnan(prev) | np.isnan(m), False, m > prev)
    for n in (3, 5):
        for k in ("EMA", "LRC", "SuperSmoother"):
            mid = ma(k, c, v, n * D1)
            sd = pd.Series(c).rolling(n * D1).std().values
            up, lo = mid + 2 * sd, mid - 2 * sd
            R[f"bb_breakout_{n}d_{k}"] = hold_state(np.nan_to_num(c > up), np.nan_to_num(c < lo))
    for n in (5, 10):
        hh = pd.Series(c).rolling(n * D1).max().shift(1).values
        ll = pd.Series(c).rolling(n * D1).min().shift(1).values
        R[f"hilo_{n}d"] = hold_state(np.nan_to_num(c > hh), np.nan_to_num(c < ll))
    lc = np.log(c)
    for n in (5, 10, 15):
        w = n * D1
        t = pd.Series(np.arange(len(c), dtype=float)); y = pd.Series(lc)
        b = ((y * t).rolling(w).mean() - y.rolling(w).mean() * t.rolling(w).mean()) / \
            ((t * t).rolling(w).mean() - t.rolling(w).mean() ** 2)
        R[f"regression_slope_{n}d"] = np.nan_to_num(b.values) > 0
    return R


def supertrend(h, l, c, n=5, mult=2.0):
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]])))
    atr = pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().values
    mid = (h + l) / 2
    ub, lb = mid + mult * atr, mid - mult * atr
    fu, fl = ub.copy(), lb.copy()
    st = np.zeros(len(c), bool)
    for i in range(1, len(c)):
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        if st[i - 1]:
            st[i] = c[i] >= fl[i]
        else:
            st[i] = c[i] > fu[i]
    st[:n] = False
    return st


def net_returns(close, state):
    r = np.r_[0, close[1:] / close[:-1] - 1]
    pos = np.r_[0, state[:-1].astype(float)]
    turn = np.abs(np.diff(np.r_[0, pos]))
    return pos * r - FEE * turn, r, pos


def main():
    d = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))
    C, Hh, Ll, QV = d["c"].loc[:END], d["h"].loc[:END], d["l"].loc[:END], d["qv"].loc[:END]
    daily_ret, daily_hold, states = {}, {}, {}
    for sym in C.columns:
        s = C[sym].dropna()
        if len(s) < 60 * D1:
            continue
        c, v = s.values, QV[sym].reindex(s.index).fillna(0).values + 1e-9
        idx = s.index + pd.Timedelta(hours=1)
        for name, st in hourly_rules(c, v).items():
            rn, r, pos = net_returns(c, st)
            daily_ret.setdefault(name, {})[sym] = pd.Series(np.log1p(rn), index=idx).resample("D").sum().pipe(np.expm1)
            states.setdefault(name, {})[sym] = (c, st)
        hr = pd.Series(np.log1p(np.r_[0, c[1:] / c[:-1] - 1]), index=idx).resample("D").sum().pipe(np.expm1)
        daily_hold[sym] = hr
        dd = pd.DataFrame({"h": Hh[sym], "l": Ll[sym], "c": C[sym]}).dropna().resample("D").agg({"h": "max", "l": "min", "c": "last"}).dropna()
        for m in (1.5, 2.0, 2.5):
            st = supertrend(dd.h.values, dd.l.values, dd.c.values, 5, m)
            rn, _, _ = net_returns(dd.c.values, st)
            nm = f"supertrend_5d_x{m}"
            daily_ret.setdefault(nm, {})[sym] = pd.Series(rn, index=dd.index + pd.Timedelta(days=1))
            states.setdefault(nm, {})[sym] = (dd.c.values, st)
    names = list(daily_ret)
    assert len(names) == 41, len(names)
    hold = pd.DataFrame(daily_hold).sort_index()

    # ---------- 1. the article's view: average total return per date range ----------
    ranges = [("2022-01-01", "2026-03-31", "Jan 2022 - Mar 2026 (all)"), ("2023-01-01", "2026-03-31", "Jan 2023 - Mar 2026"),
              ("2024-01-01", "2026-03-31", "Jan 2024 - Mar 2026"), ("2022-01-01", "2022-12-31", "2022 (bear)"),
              ("2023-01-01", "2023-12-31", "2023"), ("2024-01-01", "2024-12-31", "2024"), ("2025-01-01", "2025-12-31", "2025")]
    tot = {}
    print("PART 5 - DEANDREE's 41 strategies on data after publication (35 coins, 0.10% per trade)\n")
    print("1) The article's own view: average total return across coins (each coin bought/started on the range start)")
    for lo, hi, lab in ranges:
        hr = (1 + hold.loc[lo:hi]).prod() - 1
        res = {n: ((1 + pd.DataFrame(daily_ret[n]).loc[lo:hi]).prod() - 1) for n in names}
        avg = pd.Series({n: v.mean() for n, v in res.items()})
        beat = (avg > hr.mean()).sum()
        btc_h = hr.get("BTCUSDT")
        btc_beat = sum(res[n].get("BTCUSDT", np.nan) > btc_h for n in names)
        tot[lab] = dict(hold=hr.mean(), best=avg.idxmax(), best_v=avg.max(), median=avg.median(), beat=int(beat), btc_beat=int(btc_beat), btc_hold=btc_h)
        print(f"  {lab:26s} B&H avg {hr.mean():+7.1%} | strategies: median {avg.median():+7.1%}, best {avg.max():+7.1%} ({avg.idxmax()}) | "
              f"beat B&H avg {beat}/41 | on BTC beat B&H ({btc_h:+.0%}) {btc_beat}/41")

    # per family summary, full range
    lo, hi = "2022-01-01", "2026-03-31"
    print("\n   by family, full range (average total return across coins; B&H %+.0f%%):" % (100 * tot['Jan 2022 - Mar 2026 (all)']['hold']))
    fam = {}
    for n in names:
        f = n.split("_")[0] if not n.startswith("price") else "price_over_ma"
        f = {"xma": "MA crossover", "price_over_ma": "Price vs MA", "ma20d": "MA slope", "bb": "BB breakout", "hilo": "High/low breakout",
             "regression": "Regression slope", "supertrend": "Supertrend"}[f]
        fam.setdefault(f, []).append(((1 + pd.DataFrame(daily_ret[n]).loc[lo:hi]).prod() - 1).mean())
    for f, v in fam.items():
        print(f"     {f:20s} {len(v):2d} rules: median {np.median(v):+7.1%}, range {min(v):+7.1%} .. {max(v):+7.1%}")

    # drawdown and trade frequency (article reported ~70-80% DD, ~1 trade/week)
    dds, tpw = [], []
    for n in names:
        for sym, (c, st) in states[n].items():
            eq = np.cumprod(1 + net_returns(c, st)[0]); dds.append(1 - (eq / np.maximum.accumulate(eq)).min())
            bars_per_week = 7 if n.startswith("supertrend") else 7 * D1
            tpw.append(np.abs(np.diff(st.astype(int))).sum() / 2 / (len(st) / bars_per_week))
    print(f"\n   max drawdown, median over rule x coin: {np.median(dds):.0%} (holding the coins: "
          f"{np.median([1 - ((1 + hold[s].dropna()).cumprod() / (1 + hold[s].dropna()).cumprod().cummax()).min() for s in hold]):.0%}); "
          f"round trips per week median {np.median(tpw):.2f}")

    # ---------- 2. SPA: equal-weight basket and BTC ----------
    print("\n2) Data-snooping test (Hansen SPA, family of 41, 2022-02..2026-03, 10-day blocks)")
    ew = {n: pd.DataFrame(daily_ret[n]).loc["2022-02-01":"2026-03-31"].mean(1) for n in names}
    M = pd.DataFrame(ew).fillna(0); b = hold.loc["2022-02-01":"2026-03-31"].mean(1).reindex(M.index).fillna(0)
    spa_out = {}
    for lab, bench, mod in (("equal-weight basket", b, M),
                            ("BTC", hold["BTCUSDT"].loc["2022-02-01":"2026-03-31"],
                             pd.DataFrame({n: daily_ret[n]["BTCUSDT"] for n in names}).loc["2022-02-01":"2026-03-31"])):
        mod = mod.reindex(bench.index).fillna(0)
        r1, r2 = spa_both(bench.values, mod.values, list(mod.columns), B=2000, block=10)
        spa_out[lab] = dict(p_return=r1["consistent"], p_sharpe=r2["consistent"], best=r1["best_name"])
        ann = mod.mean() * 365
        print(f"  {lab:20s} hold {bench.mean() * 365:+6.1%}/yr | best {ann.max():+6.1%}/yr ({ann.idxmax()}) | "
              f"SPA p return {r1['consistent']:.2f}, Sharpe {r2['consistent']:.2f} | naive p of best {r1['naive_p']:.3f}")

    # ---------- 3. publication gate (drawdown) ----------
    print(f"\n3) Publication gate (drawdown tool), Bonferroni count {N_PRIOR} + {N_HERE} = {N_PRIOR + N_HERE}")
    cg.FEE, cg.R = FEE, 500
    gate = {}
    rng = np.random.default_rng(0)
    for n in names:
        rows, rule_dd, rand_dd = [], [], []
        for sym, (c, st) in states[n].items():
            hourly = not n.startswith("supertrend")
            warm = 40 * D1 if hourly else 40
            cc, ss = c[warm:], st[warm:]
            if len(cc) < (365 * D1 if hourly else 365):
                continue
            eq = np.cumprod(1 + net_returns(cc, ss)[0]); hl = cc / cc[0]
            m = len(cc); fb = [(k * m // 5, (k + 1) * m // 5) for k in range(5)]
            rows.append((cg.max_dd(eq) < cg.max_dd(hl), sum(cg.max_dd(eq[a:bb]) < cg.max_dd(hl[a:bb]) for a, bb in fb)))
            gate.setdefault(n, {}).setdefault("inputs", []).append((cc, ss))
        g1 = np.mean([r[0] for r in rows]); g2 = sum(r[1] for r in rows) / (5 * len(rows))
        gate[n].update(g1=g1, g2=g2, coins=len(rows))
    passing = [n for n in names if gate[n]["g1"] >= 0.75 and gate[n]["g2"] >= 0.75]
    for n in passing:
        rule_dd, rand_dd = [], []
        for cc, ss in gate[n]["inputs"]:
            w = ss.astype(float)
            a, bb = cg.random_timing(cc, ss, w, rng)
            rule_dd.append(a[0]); rand_dd.append(bb)
        rm, rnd = np.mean(rule_dd), np.mean(rand_dd, axis=0)
        p = (1 + (rnd <= rm).sum()) / (cg.R + 1)
        gate[n].update(p_raw=p, p_adj=min(1.0, p * (N_PRIOR + N_HERE)))
    npass = 0
    for n in names:
        g = gate[n]
        ok = g["g1"] >= 0.75 and g["g2"] >= 0.75 and g.get("p_adj", 1) < 0.10
        npass += ok
        g["verdict"] = "PASS" if ok else "FAIL"
        if n in passing or ok:
            print(f"  {n:30s} G1 {g['g1']:.0%}  G2 {g['g2']:.0%}  G3 adj p {g.get('p_adj', float('nan')):.3f}  {g['verdict']}")
    print(f"  {len(names) - len(passing)} rules failed G1 or G2 before G3; {npass}/41 pass the whole gate")

    # ---------- 4. when does it profit ----------
    btcd = C["BTCUSDT"].resample("D").last()
    lab = pd.DataFrame(index=btcd.index)
    lab["trend"] = np.where(btcd >= btcd.rolling(200).mean(), "bull", "bear")
    vol = np.log(btcd).diff().rolling(30).std() * np.sqrt(365)
    thr = json.load(open(os.path.join(HERE, "results", "strategy_conditions.json")))["thresholds"]["market_vol_annualized"]
    lab["regime"] = lab.trend + "/" + np.where(vol >= thr, "high", "low")
    lab.loc[btcd.rolling(200).mean().isna() | vol.isna(), "regime"] = np.nan
    lab = lab.shift(1)  # known at the previous day's close (same-day labels were look-ahead; regime_persistence.py)
    export = dict(caution="DEANDREE (2020) 41 rules, replayed 2022-02..2026-03 on 35 coins (out of sample for the article). "
                          "Descriptive, in-sample buckets labelled with the previous day's regime; a hypothesis, not an edge.",
                  spa=spa_out, by_range={k: {kk: (float(vv) if isinstance(vv, (int, float, np.floating, np.integer)) else vv)
                                              for kk, vv in v.items()} for k, v in tot.items()}, rules={})
    for n in names:
        P = pd.DataFrame(daily_ret[n]).loc["2022-02-01":"2026-03-31"]
        Hd = hold.reindex(P.index)[P.columns]
        rec = dict(overall=dict(ann_return=round(float(P.stack().mean() * 365), 4), hold_ann_return=round(float(Hd.stack().mean() * 365), 4)),
                   gate=dict(g1=round(float(gate[n]["g1"]), 3), g2=round(float(gate[n]["g2"]), 3),
                             g3_p_adj=None if "p_adj" not in gate[n] else round(float(gate[n]["p_adj"]), 3), verdict=gate[n]["verdict"]),
                   regime={})
        for k in ("bear/high", "bear/low", "bull/high", "bull/low"):
            days = lab.index[lab.regime == k]
            x, y = P.reindex(days).stack(), Hd.reindex(days).stack()
            rec["regime"][k] = dict(ann_return=round(float(x.mean() * 365), 4), hold_ann_return=round(float(y.mean() * 365), 4),
                                    excess=round(float((x.mean() - y.mean()) * 365), 4), n=int(len(x)))
        export["rules"][n] = rec
    json.dump(export, open(os.path.join(HERE, "results", "deandree_conditions.json"), "w"), indent=1)
    print("\n4) regime buckets: best rule per regime (annualized, vs holding the same coins)")
    for k in ("bear/high", "bear/low", "bull/high", "bull/low"):
        best = max(names, key=lambda n: export["rules"][n]["regime"][k]["ann_return"])
        med = np.median([export["rules"][n]["regime"][k]["ann_return"] for n in names])
        e = export["rules"][best]["regime"][k]
        print(f"  {k:10s} median rule {med:+7.0%} | best {best} {e['ann_return']:+7.0%} (hold {e['hold_ann_return']:+7.0%})")


if __name__ == "__main__":
    main()
