import warnings; warnings.filterwarnings("ignore", category=DeprecationWarning)
"""Part 2B: Dichtl (2018) / Hackernoon (2020) / Hui & Chan (2019) ideas on crypto, with Hansen's SPA test.

Data: cache/daily.pkl + cache/hourly.pkl (run build_ohlcv.py first). 35 Binance spot pairs, 2022-01 -> 2026-03-31.
Long or cash (cash earns 0). Signal at the close of bar t -> position during bar t+1. Cost per unit traded.
Each coin enters the evaluation once it has 200 days of history. "EW index" = equal-weight average over the
coins that are active that day (benchmark = same coins, always invested).
"""
import itertools, sys
import numpy as np, pandas as pd
from spa import spa_both, fmt

END = "2026-03-31"
WARM = 200
B = 2000
BLOCK = 10
rng = np.random.default_rng(11)

D = {k: v.loc[:END] for k, v in pd.read_pickle("cache/daily.pkl").items()}
C = D["c"]
SYMS = list(C.columns)
R = C.pct_change()                                           # daily simple returns
age = C.notna().cumsum()
ACTIVE = (age > WARM) & R.notna()                            # coin is evaluated on this day
ACTIVE.iloc[-1] = ACTIVE.iloc[-1]
DAYS = ACTIVE.index[ACTIVE.any(axis=1)]
FULL30 = [s for s in SYMS if C[s].first_valid_index() == C.index[0]]


# ------------------------------------------------------------------ helpers
def net_from_signal(sig, ret, cost):
    """sig, ret: DataFrames (T, N). position(t) = sig(t-1). Returns net simple returns (T, N)."""
    pos = sig.shift(1).fillna(0.0)
    turn = (pos - pos.shift(1).fillna(0.0)).abs()
    return pos * ret.fillna(0.0) - cost * turn, pos


def ew(netdf, active=ACTIVE, cols=None):
    cols = cols or SYMS
    m = active[cols]
    x = netdf[cols].where(m)
    return x.mean(axis=1).reindex(DAYS)


BH_EW = ew(R)


def sharpe(x):
    x = np.asarray(x, float)
    return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else 0.0


def cagr(x):
    x = np.asarray(x, float)
    return np.prod(1 + x) ** (365 / len(x)) - 1


def mdd(x):
    eq = np.cumprod(1 + np.asarray(x, float))
    return (eq / np.maximum.accumulate(eq) - 1).min()


def line(name, x):
    return f"  {name:26s} CAGR {cagr(x):7.1%}  Sharpe {sharpe(x):5.2f}  MaxDD {mdd(x):7.1%}"


def persist(sig, k):
    """Hui & Chan: switch only after the raw signal has held its new value k bars in a row."""
    if k == 1:
        return sig
    a = sig.values
    out = np.full_like(a, np.nan)
    for j in range(a.shape[1]):
        cur, run, last = 0.0, 0, None
        for i in range(a.shape[0]):
            s = a[i, j]
            if np.isnan(s):
                continue
            run = run + 1 if s == last else 1
            last = s
            if s != cur and run >= k:
                cur = s
            out[i, j] = cur
    return pd.DataFrame(out, sig.index, sig.columns)


# ------------------------------------------------------------------ daily Dichtl-style rules
def daily_rules():
    S = {}
    for s, l in itertools.product([1, 2, 3, 5, 10], [20, 50, 100, 200]):
        S[f"MA{s}-{l}"] = (C.rolling(s).mean() >= C.rolling(l).mean()).astype(float).where(C.rolling(l).mean().notna())
    for m in [7, 14, 30, 60, 90, 180]:
        S[f"MOM{m}"] = (C >= C.shift(m)).astype(float).where(C.shift(m).notna())
    sgn = np.sign(C.diff()).replace(0, 1)
    obv = (D["qv"] * sgn).cumsum()
    for s, l in itertools.product([1, 2, 3, 5, 10], [20, 50, 100]):
        S[f"OBV{s}-{l}"] = (obv.rolling(s).mean() >= obv.rolling(l).mean()).astype(float).where(obv.rolling(l).mean().notna())
    return S


def dow_rules():
    """126 weekday masks (Dichtl's calendar family, weekly version). Position for day t+1 uses its weekday."""
    nxt_dow = np.r_[C.index.dayofweek.values[1:], (C.index.dayofweek.values[-1] + 1) % 7]
    S = {}
    for mask in range(1, 127):
        bits = np.array([(mask >> i) & 1 for i in range(7)], float)
        col = bits[nxt_dow]
        S["DOW[" + "".join("MTWTFSS"[i] if bits[i] else "." for i in range(7)) + "]"] = \
            pd.DataFrame(np.repeat(col[:, None], len(SYMS), 1), C.index, SYMS).where(C.notna())
    return S


# ------------------------------------------------------------------ Hackernoon rules on hourly bars
def wma_cs(x, n):
    """Weighted MA (weights n..1, newest heaviest) via cumulative sums. x: ndarray (T, N), NaN-free."""
    T = x.shape[0]
    k = np.arange(1, T + 1, dtype=float)[:, None]
    cs = np.cumsum(x, 0)
    cks = np.cumsum(k * x, 0)
    out = np.full_like(x, np.nan)
    s1 = cs[n - 1:] - np.r_[np.zeros((1, x.shape[1])), cs[:-n]]
    s2 = cks[n - 1:] - np.r_[np.zeros((1, x.shape[1])), cks[:-n]]
    tmn = (k[n - 1:] - n)
    out[n - 1:] = (s2 - tmn * s1) / (n * (n + 1) / 2)
    return out


def hma(x, n):
    return wma_cs(np.nan_to_num(2 * wma_cs(x, n // 2) - wma_cs(x, n)), int(np.sqrt(n)))


def hourly_rules():
    H = {k: v.loc[:END + " 23:00"] for k, v in pd.read_pickle("cache/hourly.pkl").items()}
    c = H["c"].ffill()
    valid = H["c"].notna().cumsum() > 0
    cv = c.bfill().values                                     # leading NaNs filled; masked by `valid`/ACTIVE later
    idx, cols = c.index, c.columns
    df = lambda a: pd.DataFrame(a, idx, cols)
    ma = {"SMA": lambda n: c.rolling(n).mean(), "EMA": lambda n: c.ewm(span=n, adjust=False).mean(),
          "WMA": lambda n: df(wma_cs(cv, n)), "HMA": lambda n: df(hma(cv, n))}
    S = {}
    for t in ["SMA", "EMA", "WMA", "HMA"]:                       # MA crossover 5d / 40d
        S[f"HN-Xover-{t}-5d/40d"] = (ma[t](120) >= ma[t](960)).astype(float)
    for t in ["SMA", "EMA", "HMA"]:                              # price above 30d MA
        S[f"HN-PriceMA-{t}-30d"] = (c >= ma[t](720)).astype(float)
    for t in ["SMA", "EMA"]:                                     # 20d MA rising over last day
        m = ma[t](480)
        S[f"HN-MAslope-{t}-20d"] = (m > m.shift(24)).astype(float)
    for n in [120, 240, 360]:                                    # log-price regression slope > 0
        y = np.log(c)
        k = pd.Series(np.arange(len(c), dtype=float), idx)
        sk, sy = k.rolling(n).sum(), y.rolling(n).sum()
        sky = y.mul(k, axis=0).rolling(n).sum()
        skk = (k * k).rolling(n).sum()
        slope = (sky.mul(n) - sy.mul(sk, axis=0)).div(n * skk - sk * sk, axis=0)
        S[f"HN-LinReg-{n // 24}d"] = (slope > 0).astype(float)
    for n in [120, 240]:                                         # high/low breakout
        hi = H["h"].ffill().rolling(n).max().shift(1)
        lo = H["l"].ffill().rolling(n).min().shift(1)
        st = pd.DataFrame(np.where(c > hi, 1.0, np.where(c < lo, 0.0, np.nan)), idx, cols)
        S[f"HN-HiLo-{n // 24}d"] = st.ffill().fillna(0.0)
    for n, t in itertools.product([72, 120], ["SMA", "EMA"]):   # Bollinger breakout, exit at middle band
        mid = ma[t](n)
        up = mid + 2 * c.rolling(n).std()
        st = pd.DataFrame(np.where(c > up, 1.0, np.where(c < mid, 0.0, np.nan)), idx, cols)
        S[f"HN-BBbreak-{t}-{n // 24}d"] = st.ffill().fillna(0.0)
    for k in S:
        S[k] = S[k].where(valid)
    return S, c


def supertrend_daily(mult, n=5):
    h, l, c = D["h"], D["l"], C
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()]).groupby(level=0).max()
    atr = tr.rolling(n).mean()
    mid = (h + l) / 2
    ub, lb = (mid + mult * atr).values, (mid - mult * atr).values
    cv = c.values
    out = np.full(cv.shape, np.nan)
    for j in range(cv.shape[1]):
        fu = fl = np.nan
        trend = 1.0
        for i in range(cv.shape[0]):
            if np.isnan(ub[i, j]) or np.isnan(cv[i, j]):
                continue
            pc = cv[i - 1, j] if i else np.nan
            fu = ub[i, j] if (np.isnan(fu) or ub[i, j] < fu or pc > fu) else fu
            fl = lb[i, j] if (np.isnan(fl) or lb[i, j] > fl or pc < fl) else fl
            if trend == 1.0 and cv[i, j] < fl:
                trend = 0.0
            elif trend == 0.0 and cv[i, j] > fu:
                trend = 1.0
            out[i, j] = trend
    return pd.DataFrame(out, c.index, c.columns)


def hourly_to_daily_net(sig_h, c_h, cost):
    rh = c_h.pct_change()
    net, _ = net_from_signal(sig_h, rh, cost)
    lg = np.log1p(net).groupby(net.index.floor("D")).sum()
    return np.expm1(lg).reindex(C.index)


# ------------------------------------------------------------------ build everything
def build(cost):
    out = {}
    pos = {}
    for k, s in DAILY.items():
        out[k], pos[k] = net_from_signal(s, R, cost)
    for k, s in PERSIST.items():
        out[k], pos[k] = net_from_signal(s, R, cost)
    for k, s in DOW.items():
        out[k], _ = net_from_signal(s, R, cost)
    for k, s in HOURLY.items():
        out[k] = hourly_to_daily_net(s, C_H, cost)
    for k, s in ST.items():
        out[k], pos[k] = net_from_signal(s, R, cost)
    return out, pos


def family(nets, names, cols=None):
    M = np.column_stack([ew(nets[k], cols=cols).values for k in names])
    return M


def spa_line(label, bench, M, names, block=BLOCK, Bn=B):
    r1, r2 = spa_both(np.asarray(bench), M, names, B=Bn, block=block)
    print(fmt(label, r1, r2))
    return r1, r2


print("building signals...", file=sys.stderr)
DAILY = daily_rules()
BASE = list(DAILY)
PERSIST = {}
for k in BASE:
    for p in (2, 3):
        PERSIST[f"{k}-p{p}"] = persist(DAILY[k], p)
DOW = dow_rules()
HOURLY, C_H = hourly_rules()
ST = {f"HN-Supertrend-{m}": supertrend_daily(m) for m in (1.5, 2.0, 2.5)}
HN = list(HOURLY) + list(ST)
print("signals built", file=sys.stderr)

NETS, POS = build(0.0015)


def section(t):
    print("\n" + "=" * 100 + f"\n{t}\n" + "=" * 100)


def main():
    print(f"Coins: {len(SYMS)} ({len(FULL30)} with full history). Evaluation {DAYS[0].date()}..{DAYS[-1].date()} "
          f"({len(DAYS)} days). Cost 15 bps per unit traded unless stated. SPA: B={B}, mean block {BLOCK} days.")

    # ---------------- T1 headline
    section("T1. Equal-weight crypto index: headline numbers")
    print(line("Buy & hold (EW index)", BH_EW))
    for k in ["MA1-20", "MA1-50", "MA1-100", "MA1-200", "MOM30", "MOM90", "OBV2-50", "MOM30-p3",
              "HN-Xover-EMA-5d/40d", "HN-HiLo-10d", "HN-Supertrend-2.0", "HN-BBbreak-SMA-5d", "DOW[....FS.]"]:
        print(line(k, ew(NETS[k])))
    allk = BASE + list(PERSIST) + HN
    sh = pd.Series({k: sharpe(ew(NETS[k])) for k in allk}).sort_values(ascending=False)
    print("  Top 10 of all trend rules by Sharpe:", ", ".join(f"{k} {v:.2f}" for k, v in sh.head(10).items()))
    print(f"  Rules with higher Sharpe than B&H ({sharpe(BH_EW):.2f}): {(sh > sharpe(BH_EW)).sum()} of {len(sh)}")
    dd = pd.Series({k: mdd(ew(NETS[k])) for k in allk})
    print(f"  Rules with smaller max drawdown than B&H ({mdd(BH_EW):.1%}): {(dd > mdd(BH_EW)).sum()} of {len(dd)}")

    # ---------------- T2 SPA per family
    section("T2. Hansen SPA test on the EW index (does the BEST rule beat B&H after accounting for the search?)")
    fams = [("Dichtl trend rules (41)", BASE), ("Trend + Hui-Chan waits (123)", BASE + list(PERSIST)),
            ("Hackernoon rules (21)", HN), ("Day-of-week rules (126)", list(DOW)),
            ("Everything (270)", BASE + list(PERSIST) + HN + list(DOW))]
    for lab, names in fams:
        spa_line(lab, BH_EW, family(NETS, names), names)

    # ---------------- T3 BTC / ETH / full-history universe
    section("T3. Different universes")
    for lab, cols in [("BTC only", ["BTCUSDT"]), ("ETH only", ["ETHUSDT"]), ("30 full-history coins", FULL30)]:
        b = ew(R, cols=cols).dropna()
        names = BASE + list(PERSIST) + HN
        M = np.column_stack([ew(NETS[k], cols=cols).reindex(b.index).values for k in names])
        print(line(f"{lab}: buy & hold", b))
        for k in ["MA1-50", "MA1-200", "MOM30-p3", "HN-Xover-EMA-5d/40d"]:
            print(line(f"{lab}: {k}", ew(NETS[k], cols=cols).reindex(b.index)))
        spa_line(f"{lab}: trend+waits+HN (144)", b, M, names)

    # ---------------- T4 per-coin breadth
    section("T4. Coin by coin: does the best trend rule beat that coin's own buy & hold? (144 rules, SPA each)")
    names = BASE + list(PERSIST) + HN
    rows = []
    for s in SYMS:
        m = ACTIVE[s]
        b = R[s][m].values
        M = np.column_stack([NETS[k][s][m].values for k in names])
        r1, r2 = spa_both(b, M, names, B=1000, block=BLOCK)
        rows.append((s, r2["consistent"], r2["best_name"], sharpe(b), sharpe(NETS["MA1-50"][s][m]),
                     mdd(b), mdd(NETS["MA1-50"][s][m])))
    t = pd.DataFrame(rows, columns=["coin", "spa_p_sharpe", "best", "bh_sharpe", "ma50_sharpe", "bh_mdd", "ma50_mdd"])
    print(t.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"\n  Coins where SPA p < 0.10: {(t.spa_p_sharpe < 0.10).sum()} of {len(t)}  (pure luck would give about {0.10 * len(t):.1f})")
    print(f"  MA1-50 higher Sharpe than B&H: {(t.ma50_sharpe > t.bh_sharpe).sum()}/{len(t)};"
          f" smaller drawdown: {(t.ma50_mdd > t.bh_mdd).sum()}/{len(t)}")

    # ---------------- T5 Hui-Chan persistence, systematically
    section("T5. Hui & Chan 'wait 2-3 days before switching' applied to all 41 Dichtl rules (EW index)")
    rows = []
    for k in BASE:
        trades = lambda kk: (POS[kk].diff().abs().where(ACTIVE).sum().sum()) / ACTIVE.sum().sum() * 365
        rows.append((k, sharpe(ew(NETS[k])), sharpe(ew(NETS[k + "-p2"])), sharpe(ew(NETS[k + "-p3"])),
                     trades(k), trades(k + "-p3")))
    t = pd.DataFrame(rows, columns=["rule", "sharpe", "sharpe_p2", "sharpe_p3", "switches_yr", "switches_yr_p3"])
    print(t.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"\n  Wait-2 improved Sharpe in {(t.sharpe_p2 > t.sharpe).sum()}/41 rules; wait-3 in {(t.sharpe_p3 > t.sharpe).sum()}/41."
          f"  Median change: p2 {np.median(t.sharpe_p2 - t.sharpe):+.2f}, p3 {np.median(t.sharpe_p3 - t.sharpe):+.2f}")
    print(f"  Median switches per coin per year: {t.switches_yr.median():.1f} -> {t.switches_yr_p3.median():.1f} with wait-3")

    # ---------------- T6 cost sensitivity
    section("T6. Trading-cost sensitivity (EW index, trend + waits + Hackernoon = 144 rules)")
    for cost in (0.0, 0.0005, 0.0010, 0.0030):
        nets, _ = build(cost)
        names = BASE + list(PERSIST) + HN
        M = family(nets, names)
        bestk = names[int(np.argmax([sharpe(M[:, i]) for i in range(M.shape[1])]))]
        print(f"  cost {cost * 1e4:4.0f} bps: best Sharpe {bestk} = {sharpe(M[:, names.index(bestk)]):.2f}"
              f" (B&H {sharpe(BH_EW):.2f}); MA1-50 {sharpe(ew(nets['MA1-50'])):.2f}, HN-Xover-EMA {sharpe(ew(nets['HN-Xover-EMA-5d/40d'])):.2f}")
        spa_line(f"  cost {cost * 1e4:.0f} bps", BH_EW, M, names)

    # ---------------- T7 year by year
    section("T7. Year by year total return (EW index / BTC)")
    yrs = [("2022 H2", "2022-07-20", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
           ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("2026 Q1", "2026-01-01", "2026-03-31")]
    keys = ["MA1-50", "MA1-200", "MOM30", "MOM30-p3", "HN-Xover-EMA-5d/40d", "HN-Supertrend-2.0", "HN-HiLo-10d"]
    for lab, cols in [("EW index", None), ("BTC", ["BTCUSDT"])]:
        tab = {}
        b = ew(R, cols=cols)
        for yl, a, z in yrs:
            row = {"Buy & hold": np.prod(1 + b.loc[a:z].dropna()) - 1}
            for k in keys:
                row[k] = np.prod(1 + ew(NETS[k], cols=cols).loc[a:z].dropna()) - 1
            tab[yl] = row
        print(f"\n  {lab}")
        print(pd.DataFrame(tab).to_string(float_format=lambda v: f"{v:+.0%}"))

    # ---------------- T8 walk-forward selection
    section("T8. Walk-forward: every quarter pick the rule with the best trailing-365-day Sharpe, trade it next quarter")
    names = BASE + list(PERSIST) + HN
    for lab, cols in [("EW index", None), ("BTC", ["BTCUSDT"])]:
        P = pd.DataFrame({k: ew(NETS[k], cols=cols) for k in names})
        b = ew(R, cols=cols)
        qs = pd.date_range(P.index[0] + pd.Timedelta(days=365), P.index[-1], freq="QS")
        out, picks = [], []
        prev = None
        for q0, q1 in zip(qs, list(qs[1:]) + [P.index[-1] + pd.Timedelta(days=1)]):
            hist = P.loc[q0 - pd.Timedelta(days=365):q0 - pd.Timedelta(days=1)]
            k = hist.apply(sharpe).idxmax()
            seg = P[k].loc[q0:q1 - pd.Timedelta(days=1)].copy()
            if prev is not None and prev != k and k in POS and prev in POS:      # switching cost (daily-signal rules)
                cc = cols or SYMS
                d0 = seg.index[0]
                sw = (POS[k].loc[d0, cc] - POS[prev].loc[d0, cc]).abs().where(ACTIVE.loc[d0, cc]).mean()
                seg.iloc[0] -= 0.0015 * (0 if np.isnan(sw) else sw)
            out.append(seg)
            picks.append(k)
            prev = k
        wf = pd.concat(out)
        bb = b.loc[wf.index]
        print(f"\n  {lab}: {wf.index[0].date()}..{wf.index[-1].date()}, picks: {', '.join(picks)}")
        print(line("Buy & hold", bb))
        print(line("Walk-forward selection", wf))
        best_hind = P.loc[wf.index].apply(sharpe).idxmax()
        print(line(f"Best in hindsight ({best_hind})", P[best_hind].loc[wf.index]))
        r1, r2 = spa_both(bb.values, wf.values[:, None], ["WF"], B=B, block=BLOCK)
        print(f"  walk-forward vs B&H: p(return)={r1['consistent']:.2f}  p(Sharpe)={r2['consistent']:.2f}")

    # ---------------- T9 SPA sanity check with random rules
    section("T9. Sanity check: SPA on 147 RANDOM in/out rules (no information) - how often does it cry 'edge'?")
    b = R["BTCUSDT"][ACTIVE["BTCUSDT"]].values
    n = len(b)
    hits1 = hits2 = 0
    reps = 100
    for rep in range(reps):
        # random regimes: switch with prob 1/20 per day, ~70% time invested; 15 bps per switch
        sw = rng.random((n, 147)) < 0.05
        state = rng.random((n, 147)) < 0.7
        pos = np.where(sw, state, np.nan)
        pos[0] = 1
        pos = pd.DataFrame(pos).ffill().values
        prevp = np.r_[np.zeros((1, 147)), pos[:-1]]
        M = pos * b[:, None] - 0.0015 * np.abs(pos - prevp)
        r1, r2 = spa_both(b, M, [str(i) for i in range(147)], B=500, block=BLOCK, seed=rep)
        hits1 += r1["consistent"] < 0.10
        hits2 += r2["consistent"] < 0.10
    print(f"  BTC, {reps} repetitions: SPA p<0.10 on return in {hits1}/{reps}, on Sharpe in {hits2}/{reps}"
          f"  (a correct test should be at or below ~10)")

    # ---------------- T10 block length
    section("T10. Bootstrap block-length sensitivity (EW index, 144 trend rules)")
    names = BASE + list(PERSIST) + HN
    M = family(NETS, names)
    for blk in (3, 10, 30):
        spa_line(f"mean block {blk} days", BH_EW, M, names, block=blk)


if __name__ == "__main__":
    main()
