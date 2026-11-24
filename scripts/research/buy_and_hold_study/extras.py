"""Skill-vs-luck, overfitting probability, leverage/volatility drag, savings-vs-returns."""
import numpy as np, pandas as pd, itertools
import strategies
from strategies import *
from engine import *
rng = np.random.default_rng(7)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
F = lambda t: t.to_string(float_format=lambda x: f"{x:8.3f}")

# ---------------------------------------------------------------- 1. how long to tell skill from luck
print("=" * 90); print("1. SKILL vs LUCK: active return vs buy & hold, and years of data needed for t = 2")
def skill_table(streams, bench, start, ppy):
    b = streams[bench][start:]; rows = {}
    for k, r in streams.items():
        if k == bench: continue
        a = r[start:] - b; yrs = len(a) / ppy
        ir = a.mean() / a.std() * np.sqrt(ppy)
        rows[k] = {"active ret/yr": a.mean() * ppy, "tracking err": a.std() * np.sqrt(ppy), "info ratio": ir,
                   "t-stat": ir * np.sqrt(yrs), "years in sample": yrs,
                   "years needed (t=2)": (2 / ir) ** 2 if ir > 0 else np.inf}
    return pd.DataFrame(rows).T
eq_h = {k: eq_strategy(Re, *v)[0] for k, v in EQ_HEADLINE.items()}
print("\nEQUITIES (vs Buy & hold NASDAQ, 1978-2026)"); print(F(skill_table(eq_h, "Buy & hold NASDAQ", S0e + 1, 252)))
cr_h = {k: cr_strategy(Rr, PXr, *v, sma_src=sma_real)[0] for k, v in CR_HEADLINE.items()}
print("\nCRYPTO (vs BTC buy & hold, 2022-04 to 2026-03)"); print(F(skill_table(cr_h, "BTC buy & hold", 91, 365)))

# ---------------------------------------------------------------- 2. Probability of Backtest Overfitting (CSCV)
print("=" * 90); print("2. PROBABILITY OF BACKTEST OVERFITTING (Bailey, Borwein, Lopez de Prado & Zhu 2015, CSCV, 16 blocks)")
def pbo(streams, start, ppy, S=16):
    names = list(streams); X = np.vstack([streams[k][start:] for k in names]); V, T = X.shape
    blocks = np.array_split(np.arange(T), S)
    s1 = np.stack([X[:, b].sum(1) for b in blocks], 1); s2 = np.stack([(X[:, b] ** 2).sum(1) for b in blocks], 1)
    n = np.array([len(b) for b in blocks])
    combos = list(itertools.combinations(range(S), S // 2))
    lam, deg, best_counts = [], [], {}
    for c in combos:
        m = np.zeros(S, bool); m[list(c)] = True
        def sh(mask):
            N = n[mask].sum(); mu = s1[:, mask].sum(1) / N; var = s2[:, mask].sum(1) / N - mu ** 2
            return mu / np.sqrt(var) * np.sqrt(ppy)
        is_, oos = sh(m), sh(~m); j = int(np.argmax(is_))
        w = (np.argsort(np.argsort(oos))[j] + 1) / (V + 1)    # OOS relative rank of IS winner
        lam.append(np.log(w / (1 - w))); deg.append((is_[j], oos[j]))
        best_counts[names[j]] = best_counts.get(names[j], 0) + 1
    lam = np.array(lam); deg = np.array(deg)
    return dict(variants=V, PBO=np.mean(lam <= 0), IS_best_Sharpe=np.median(deg[:, 0]), OOS_Sharpe_of_IS_best=np.median(deg[:, 1]),
                OOS_median_all=np.nan, top_picks=sorted(best_counts.items(), key=lambda x: -x[1])[:4])
eq_streams = {k: eq_strategy(Re, *v)[0] for k, v in EQ_GRID.items()}
cr_streams = {k: cr_strategy(Rr, PXr, *v, sma_src=sma_real)[0] for k, v in CR_GRID.items()}
fams = {
 "EQ trend SMA": ({k: eq_streams[k] for k in eq_streams if k.startswith("sma")}, S0e + 1, 252),
 "EQ TS momentum": ({k: eq_streams[k] for k in eq_streams if k.startswith("tsmom")}, S0e + 1, 252),
 "EQ stock/bond mixes": ({k: eq_streams[k] for k in eq_streams if k.startswith("crp")}, S0e + 1, 252),
 "EQ everything": (eq_streams, S0e + 1, 252),
 "CR BTC trend": ({k: cr_streams[k] for k in cr_streams if k.startswith("trend")}, 91, 365),
 "CR XS momentum": ({k: cr_streams[k] for k in cr_streams if k.startswith("mom")}, 91, 365),
 "CR everything": (cr_streams, 91, 365),
}
rows = {}
for name, (s, st, ppy) in fams.items():
    r = pbo(s, st, ppy); rows[name] = r
print(pd.DataFrame(rows).T.drop(columns="OOS_median_all").to_string())

# ---------------------------------------------------------------- 3. leverage & volatility drag
print("=" * 90); print("3. LEVERAGE: daily-rebalanced L x NASDAQ, borrowing at cash rate + 1%/yr, 1978-2026")
nq = ER.NASDAQ.values; cash = ER.Cash.values; sl = slice(S0e + 1, None)
rows = {}
for L in [1, 1.5, 2, 3, 4]:
    r = np.maximum(L * nq - (L - 1) * (cash + 0.01 / 252), -1.0)[sl][None]
    st = stats(r, 252, cash[sl][None]); eqc = np.cumprod(1 + r[0])
    rows[f"{L}x"] = {"CAGR": st["CAGR"][0], "Vol": st["Vol"][0], "MaxDD": st["MaxDD"][0],
                     "arith. mean/yr": r.mean() * 252, "final multiple": eqc[-1]}
print(F(pd.DataFrame(rows).T))
mu, sig = nq[sl].mean() * 252 - cash[sl].mean() * 252, nq[sl].std() * np.sqrt(252)
print(f"Kelly-optimal leverage (mu_excess/sigma^2) for NASDAQ ~ {mu/sig**2:.2f}x  (mu_ex={mu:.3f}, sigma={sig:.3f})")

print("\nMonte Carlo (1-year blocks, 1000 paths x 48y): leveraged NASDAQ")
ix = stationary_bootstrap(len(ER) - S0e - 1, 1000, 252, rng)
nqb, cb = nq[sl][ix], cash[sl][ix]
rows = {}
for L in [1, 1.5, 2, 3, 4]:
    r = np.maximum(L * nqb - (L - 1) * (cb + 0.01 / 252), -1.0)
    eqc = np.cumprod(1 + r, 1); st = stats(r, 252)
    rows[f"{L}x"] = {"CAGR p5": np.percentile(st["CAGR"], 5), "CAGR p50": np.median(st["CAGR"]), "CAGR p95": np.percentile(st["CAGR"], 95),
                     "P(lose >90% at some point)": np.mean(st["MaxDD"] < -.9), "P(ends below start)": np.mean(eqc[:, -1] < 1),
                     "P(beats 1x)": np.nan}
base = None
for L in [1, 1.5, 2, 3, 4]:
    r = np.maximum(L * nqb - (L - 1) * (cb + 0.01 / 252), -1.0); c = stats(r, 252)["CAGR"]
    if L == 1: base = c
    else: rows[f"{L}x"]["P(beats 1x)"] = np.mean(c > base)
print(F(pd.DataFrame(rows).T))

print("\nBTC leverage, 2022-04 to 2026-03 (daily rebalanced, borrow 5%/yr)")
b = np.nan_to_num(CR["BTCUSDT"].values)[91:]
rows = {}
for L in [1, 2, 3, 5]:
    r = np.maximum(L * b - (L - 1) * 0.05 / 365, -1)[None]; st = stats(r, 365)
    rows[f"{L}x"] = {"CAGR": st["CAGR"][0], "MaxDD": st["MaxDD"][0], "final multiple": np.prod(1 + r)}
print(F(pd.DataFrame(rows).T))

# ---------------------------------------------------------------- 4. savings rate vs return
print("=" * 90); print("4. SAVINGS vs RETURNS: monthly contribution for 30 years (real returns)")
def fv(pm, rate, years=30):
    i = rate / 12; n = years * 12; return pm * ((1 + i) ** n - 1) / i
rows = {}
for pm in [500, 750, 1000]:
    rows[f"save {pm}/mo"] = {f"{r:.0%}/yr": fv(pm, r) for r in [0.04, 0.05, 0.06, 0.07]}
print(pd.DataFrame(rows).T.to_string(float_format=lambda x: f"{x:12,.0f}"))
print(f"extra 1%/yr (5->6%) on 500/mo: +{fv(500,.06)-fv(500,.05):,.0f}; saving 50% more at 5%: +{fv(750,.05)-fv(500,.05):,.0f}")
print(f"fees: 1%/yr fee on 500/mo at 6% gross over 30y costs {fv(500,.06)-fv(500,.05):,.0f} ({1-fv(500,.05)/fv(500,.06):.0%} of final wealth)")
