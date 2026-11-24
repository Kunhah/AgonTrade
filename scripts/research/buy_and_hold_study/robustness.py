import numpy as np, pandas as pd, sys, time
import strategies
from strategies import *
from engine import *
rng = np.random.default_rng(42)
# =====================================================================
# 1. WALK-FORWARD
# =====================================================================
def walk_forward(streams, S0, train, test, cost, ppy, rf=None, objective="Sharpe", bench="bh"):
    names = list(streams); X = np.vstack([streams[k] for k in names])  # (V, T)
    T = X.shape[1]; picks = []; oos = np.zeros(T); prev = None; t = S0 + 1 + train
    oos_start = t
    while t < T:
        tr = slice(t - train, t); te = slice(t, min(t + test, T))
        st = stats(X[:, tr], ppy, None if rf is None else rf[tr][None])
        j = int(np.argmax(st[objective])); oos[te] = X[j, te]
        if prev is not None and j != prev: oos[t] -= 2 * cost
        picks.append((t, names[j])); prev = j; t += test
    ev = slice(oos_start, T)
    rfe = None if rf is None else rf[ev][None]
    res = {"Walk-forward (OOS)": {k: v[0] for k, v in stats(oos[None, ev], ppy, rfe).items()},
           "Buy & hold (same OOS window)": {k: v[0] for k, v in stats(X[names.index(bench)][None, ev], ppy, rfe).items()}}
    full = stats(X[:, ev], ppy, rfe); jb = int(np.argmax(full[objective]))
    res[f"Best in hindsight ({names[jb]})"] = {k: v[jb] for k, v in full.items()}
    res["Median of all variants"] = {k: np.median(v) for k, v in full.items()}
    return pd.DataFrame(res).T, picks, oos_start

print("=" * 100); print("WALK-FORWARD"); t0 = time.time()
eq_streams = {k: eq_strategy(Re, *v)[0] for k, v in EQ_GRID.items()}
rf_e = ER.Cash.values
wf_rows = {}
families = {"Trend SMA (all lengths x cash/bonds)": [k for k in EQ_GRID if k.startswith("sma")],
            "TS momentum (all lookbacks)": [k for k in EQ_GRID if k.startswith("tsmom")],
            "Stock/bond mix (weights x rebal freq)": [k for k in EQ_GRID if k.startswith("crp")],
            "Everything incl. buy & hold": list(EQ_GRID)}
for fam, keys in families.items():
    s = {k: eq_streams[k] for k in keys}; s["bh"] = eq_streams["bh"]
    for trainy in [5, 10]:
        tab, picks, os_ = walk_forward(s, S0e, 252 * trainy, 252, EQC, 252, rf_e)
        print(f"\n--- EQUITIES | {fam} | train {trainy}y, test 1y, pick by trailing Sharpe | OOS {idx[os_].date()} -> {idx[-1].date()}")
        print(tab.to_string(float_format=lambda x: f"{x:7.3f}"))
        from collections import Counter
        print("    picks:", Counter(p for _, p in picks).most_common(6))
        wf_rows[(fam, trainy)] = tab

cr_streams = {k: cr_strategy(Rr, PXr, *v, sma_src=sma_real)[0] for k, v in CR_GRID.items()}
cr_fams = {"BTC trend (SMA 20-200)": [k for k in CR_GRID if k.startswith("trend")],
           "XS momentum (lookback x top-k)": [k for k in CR_GRID if k.startswith("mom")],
           "Rebalancing (BTC/cash, EW basket)": [k for k in CR_GRID if k.startswith(("btc", "ew"))],
           "Everything incl. buy & hold": list(CR_GRID)}
for fam, keys in cr_fams.items():
    s = {k: cr_streams[k] for k in keys}; s["bh-btc"] = cr_streams["bh-btc"]
    for traind in [180, 365]:
        tab, picks, os_ = walk_forward(s, 90, traind, 91, CC, 365, bench="bh-btc")
        print(f"\n--- CRYPTO | {fam} | train {traind}d, test 91d | OOS {CR.index[os_].date()} -> {CR.index[-1].date()}")
        print(tab.to_string(float_format=lambda x: f"{x:7.3f}"))
        print("    picks:", [p for _, p in picks])
print(f"[wf {time.time()-t0:.0f}s]")

# =====================================================================
# 2. MONTE CARLO — stationary block bootstrap
# =====================================================================
def mc_table(results, bench, ppy):
    rows = {}
    b = results[bench]
    for k, st in results.items():
        rows[k] = {"CAGR p5": np.percentile(st["CAGR"], 5), "CAGR p50": np.median(st["CAGR"]), "CAGR p95": np.percentile(st["CAGR"], 95),
                   "Sharpe p50": np.median(st["Sharpe"]), "MaxDD p50": np.median(st["MaxDD"]), "MaxDD p5 (bad)": np.percentile(st["MaxDD"], 5),
                   "P(CAGR>B&H)": np.mean(st["CAGR"] > b["CAGR"]) if k != bench else np.nan,
                   "P(Sharpe>B&H)": np.mean(st["Sharpe"] > b["Sharpe"]) if k != bench else np.nan,
                   "P(MDD better)": np.mean(st["MaxDD"] > b["MaxDD"]) if k != bench else np.nan}
    return pd.DataFrame(rows).T

print("=" * 100); print("MONTE CARLO — BLOCK BOOTSTRAP"); t0 = time.time()
NP = 1000; CH = 100
for block in [21, 252]:
    res = {k: {m: [] for m in ["CAGR", "Vol", "Sharpe", "MaxDD"]} for k in EQ_HEADLINE}
    for c in range(NP // CH):
        ix = stationary_bootstrap(T_e, CH, block, rng)
        R = ER.values[ix]
        for k, v in EQ_HEADLINE.items():
            r = eq_strategy(R, *v)[:, S0e + 1:]
            st = stats(r, 252, R[:, S0e + 1:, 2])
            for m in st: res[k][m].append(st[m])
    res = {k: {m: np.concatenate(v) for m, v in d.items()} for k, d in res.items()}
    print(f"\n--- EQUITIES, {NP} paths x {(T_e-S0e)/252:.0f}y, mean block {block}d ({'~1 month: breaks long trends' if block==21 else '~1 year: keeps trends'})")
    print(mc_table(res, "Buy & hold NASDAQ", 252).to_string(float_format=lambda x: f"{x:7.3f}"))
print(f"[mc eq {time.time()-t0:.0f}s]"); t0 = time.time()

# crypto MC on the 30 always-listed coins (no NaN), evaluated after 200d warmup
oj = [ci[c] for c in orig]; Ro = np.nan_to_num(CR.values[:, oj])
strategies.cols_ = orig; strategies.orig_ = orig
for block in [10, 60]:
    res = {k: {m: [] for m in ["CAGR", "Vol", "Sharpe", "MaxDD"]} for k in CR_HEADLINE}
    for c in range(NP // CH):
        ix = stationary_bootstrap(len(Ro), CH, block, rng)
        R = Ro[ix]; PX = np.cumprod(1 + R, 1)
        for k, v in CR_HEADLINE.items():
            r = cr_strategy(R, PX, *v, S0=200)[:, 201:]
            st = stats(r, 365)
            for m in st: res[k][m].append(st[m])
    res = {k: {m: np.concatenate(v) for m, v in d.items()} for k, d in res.items()}
    print(f"\n--- CRYPTO, {NP} paths x {(len(Ro)-201)/365:.1f}y, mean block {block}d")
    print(mc_table(res, "BTC buy & hold", 365).to_string(float_format=lambda x: f"{x:7.3f}"))
print(f"[mc cr {time.time()-t0:.0f}s]"); t0 = time.time()

# =====================================================================
# 3. PERMUTATION / RANDOM-SIGNAL TESTS on the real history
# =====================================================================
print("=" * 100); print("PERMUTATION TESTS (real data): is the timing better than random timing with the same exposure?")
NPERM = 2000
def perm_report(name, actual, null):
    for m in ["CAGR", "Sharpe"]:
        p = (np.sum(null[m] >= actual[m]) + 1) / (len(null[m]) + 1)
        print(f"  {name:42s} {m:6s} actual {actual[m]:7.3f} | null p5/p50/p95 {np.percentile(null[m],5):7.3f} {np.median(null[m]):7.3f} {np.percentile(null[m],95):7.3f} | p = {p:.3f}")

# equities trend: circularly shift the monthly signal (keeps time-in-market and switch count)
pxm = np.cumprod(1 + ER.values[:, 0])[ME]
for n, fb in [(10, "cash"), (10, "bonds")]:
    cs = np.cumsum(pxm); sma = np.full_like(pxm, np.nan); sma[n-1:] = (cs[n-1:] - np.r_[0, cs[:-n]]) / n
    sig = (pxm > sma)[m0:].astype(float); S = len(sig)
    act = stats(run(Re, MEd, eq_weights_from_sig(sig[None], fb), EQC)[:, S0e+1:], 252, rf_e[S0e+1:][None])
    shifts = rng.integers(24, S - 24, NPERM)
    nullsig = np.stack([np.roll(sig, s) for s in shifts])
    null = stats(run(Re, MEd, eq_weights_from_sig(nullsig, fb), EQC)[:, S0e+1:], 252, rf_e[S0e+1:][None])
    perm_report(f"EQ trend 10m SMA else {fb} (in mkt {sig.mean():.0%})", {k: v[0] for k, v in act.items()}, null)

# crypto trend: shifted signal
strategies.cols_ = cols; strategies.orig_ = orig
daily = np.arange(90, len(CR)); jb = ci["BTCUSDT"]
for n in [50, 200]:
    sig = (px_c["BTCUSDT"].values[daily] > sma_real[n][daily]).astype(float)
    def mk(sg):
        W = np.zeros((sg.shape[0], len(daily), len(cols))); W[..., jb] = sg; return run(Rr, daily, W, CC)[:, 91:]
    act = stats(mk(sig[None]), 365)
    nullsig = np.stack([np.roll(sig, s) for s in rng.integers(60, len(sig) - 60, NPERM)])
    null = stats(mk(nullsig), 365)
    perm_report(f"CR trend BTC {n}d SMA (in mkt {sig.mean():.0%})", {k: v[0] for k, v in act.items()}, null)

# crypto momentum: random 5 coins each week among listed
for L in [30, 90]:
    D = np.arange(90, len(CR), 7)
    act = stats(cr_strategy(Rr, PXr, "mom", L, 5, sma_src=sma_real)[:, 91:], 365)
    listed = ~np.isnan(PXr[0, D - L])     # same eligibility as the real strategy
    sc = np.where(listed[None], rng.random((NPERM, len(D), len(cols))), -1)
    order = np.argsort(sc, 2)[..., -5:]; W = np.zeros((NPERM, len(D), len(cols))); np.put_along_axis(W, order, .2, 2)
    null = stats(run(Rr, D, W, CC)[:, 91:], 365)
    perm_report(f"CR momentum top5 {L}d vs random 5 coins", {k: v[0] for k, v in act.items()}, null)
print(f"[perm {time.time()-t0:.0f}s]"); t0 = time.time()

# =====================================================================
# 4. SYNTHETIC: does constant-fraction rebalancing beat buy & hold?
# =====================================================================
print("=" * 100); print("SYNTHETIC GBM: 50/50 two-asset portfolio, rebalanced weekly vs never (vol 60% each, corr 0.3, 10 bps)")
rows = {}
for years in [4, 20]:
    for gap in [0.0, 0.10, 0.20, 0.40, 0.80]:
        T = 365 * years; P = 4000; dt = 1 / 365
        z1 = rng.standard_normal((P, T)); z2 = .3 * z1 + np.sqrt(1 - .09) * rng.standard_normal((P, T))
        mu1, mu2, s = 0.10 + gap / 2, 0.10 - gap / 2, 0.60   # log-drifts differ by 'gap'
        R = np.stack([np.expm1(mu1 * dt + s * np.sqrt(dt) * z1), np.expm1(mu2 * dt + s * np.sqrt(dt) * z2)], 2)
        bh = stats(run(R, np.array([0]), np.full((P, 1, 2), .5), .001)[:, 1:], 365)
        D = np.arange(0, T, 7); rb = stats(run(R, D, np.full((P, len(D), 2), .5), .001)[:, 1:], 365)
        rows[(f"{years}y", f"growth gap {gap:.0%}")] = {"P(rebal CAGR > B&H)": np.mean(rb["CAGR"] > bh["CAGR"]),
            "median CAGR edge": np.median(rb["CAGR"] - bh["CAGR"]), "mean CAGR edge": np.mean(rb["CAGR"] - bh["CAGR"]),
            "P(rebal Sharpe > B&H)": np.mean(rb["Sharpe"] > bh["Sharpe"])}
print(pd.DataFrame(rows).T.to_string(float_format=lambda x: f"{x:7.3f}"))
print(f"[synth {time.time()-t0:.0f}s]")
