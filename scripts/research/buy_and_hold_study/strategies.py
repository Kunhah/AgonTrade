"""Strategy definitions + real-data arrays shared by robustness.py and extras.py."""
import numpy as np, pandas as pd, sys, time
from engine import *
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
pct = lambda x: f"{x*100:6.1f}%"
out = {}

# =====================================================================
# EQUITIES strategy factories (work on any (P,T,3) return array)
# =====================================================================
ER = load_equities(); idx = ER.index; T_e = len(idx)
ME = np.where(pd.Series(idx, index=idx).groupby(idx.to_period("M")).transform("max").values == idx.values)[0]
m0 = 24; S0e = ME[m0]
MEd = ME[m0:]
QE = MEd[np.isin(idx[MEd].month, [3, 6, 9, 12])]; YE = MEd[idx[MEd].month == 12]
QE = np.r_[S0e, QE[QE > S0e]]; YE = np.r_[S0e, YE[YE > S0e]]
EQC = 0.0005

def eq_weights_from_sig(sig, fallback):
    P, S = sig.shape; W = np.zeros((P, S, 3))
    W[..., 0] = sig; W[..., 1 if fallback == "bonds" else 2] = 1 - sig
    return W
def eq_strategy(R, kind, a=None, b=None):
    P = R.shape[0]
    if kind == "bh":
        return run(R, np.array([S0e]), np.tile([1., 0, 0], (P, 1, 1)), EQC)
    if kind == "crp":   # a = stock weight, b = freq
        D = {"M": MEd, "Q": QE, "Y": YE, "never": np.array([S0e])}[b]
        return run(R, D, np.tile([a, 1 - a, 0.], (P, len(D), 1)), EQC)
    px = np.cumprod(1 + R[..., 0], 1)[:, ME]; cash = np.cumprod(1 + R[..., 2], 1)[:, ME]
    if kind == "sma":   # a = months, b = fallback
        cs = np.cumsum(px, 1); sma = np.full_like(px, np.nan)
        sma[:, a - 1:] = (cs[:, a - 1:] - np.c_[np.zeros((px.shape[0], 1)), cs[:, :-a]]) / a
        sig = (px > sma)[:, m0:].astype(float)
    elif kind == "tsmom":
        sig = (px[:, m0:] / px[:, m0 - a:-a if a else None][:, :px.shape[1]-m0] >
               cash[:, m0:] / cash[:, m0 - a:px.shape[1] - a]).astype(float)
    return run(R, MEd, eq_weights_from_sig(sig, b), EQC)

EQ_HEADLINE = {
  "Buy & hold NASDAQ":          ("bh",),
  "60/40 never rebalanced":     ("crp", .6, "never"),
  "60/40 rebal yearly":         ("crp", .6, "Y"),
  "Trend 10m SMA, else cash":   ("sma", 10, "cash"),
  "Trend 10m SMA, else bonds":  ("sma", 10, "bonds"),
  "TS momentum 12m, else cash": ("tsmom", 12, "cash"),
}
EQ_GRID = {}
for n in [3, 4, 6, 8, 10, 12, 15, 18, 24]:
    for f in ["cash", "bonds"]: EQ_GRID[f"sma{n}-{f}"] = ("sma", n, f)
for L in [1, 3, 6, 9, 12]:
    for f in ["cash", "bonds"]: EQ_GRID[f"tsmom{L}-{f}"] = ("tsmom", L, f)
for w in [.4, .5, .6, .7, .8]:
    for fq in ["M", "Q", "Y"]: EQ_GRID[f"crp{int(w*100)}-{fq}"] = ("crp", w, fq)
EQ_GRID["bh"] = ("bh",)

# =====================================================================
# CRYPTO strategy factories
# =====================================================================
px_c, CR, btc_long = load_crypto()
cols = list(CR.columns); ci = {c: j for j, c in enumerate(cols)}
orig = [c for c in cols if px_c[c].iloc[:5].notna().all()]
CC = 0.001

def cr_strategy(R, PX, kind, a=None, b=None, S0=90, sma_src=None):
    """R (P,T,N) returns, PX (P,T,N) prices (NaN = unlisted). sma_src: dict n->(T,) precomputed SMA for BTC (real data)."""
    P, T, N = PX.shape; jb = cols_.index("BTCUSDT")
    daily = np.arange(S0, T); weekly = np.arange(S0, T, 7)
    if kind == "bh1":
        W = np.zeros((P, 1, N)); W[..., cols_.index(a)] = 1; return run(R, np.array([S0]), W, CC)
    if kind == "ew":    # b = freq: never / W / D / M
        D = {"never": np.array([S0]), "W": weekly, "D": daily, "M": np.arange(S0, T, 30)}[b]
        W = np.zeros((P, len(D), N)); W[..., [cols_.index(c) for c in orig_]] = 1 / len(orig_)
        return run(R, D, W, CC)
    if kind == "btcw":  # a = BTC weight vs cash, b = freq
        D = np.array([S0]) if b == "never" else weekly
        W = np.zeros((P, len(D), N)); W[..., jb] = a; return run(R, D, W, CC)
    if kind == "btceth":
        D = np.array([S0]) if b == "never" else weekly
        W = np.zeros((P, len(D), N)); W[..., jb] = .5; W[..., cols_.index("ETHUSDT")] = .5
        return run(R, D, W, CC)
    if kind == "trend":  # a = SMA days
        if sma_src is not None: sma = sma_src[a][None]
        else:
            cs = np.cumsum(PX[..., jb], 1); sma = np.full((P, T), np.nan)
            sma[:, a - 1:] = (cs[:, a - 1:] - np.c_[np.zeros((P, 1)), cs[:, :-a]]) / a
        sig = (PX[:, daily, jb] > sma[:, daily]).astype(float)
        W = np.zeros((P, len(daily), N)); W[..., jb] = sig; return run(R, daily, W, CC)
    if kind in ("mom", "rev"):  # a = lookback, b = k
        D = weekly; lr = PX[:, D] / PX[:, D - a] - 1
        lr = np.where(np.isnan(lr), -np.inf if kind == "mom" else np.inf, lr)
        order = np.argsort(lr if kind == "mom" else -lr, axis=2)[..., -b:]
        W = np.zeros((P, len(D), N)); np.put_along_axis(W, order, 1 / b, axis=2)
        return run(R, D, W, CC)

CR_HEADLINE = {
  "BTC buy & hold":                 ("bh1", "BTCUSDT"),
  "EW 30 coins buy & hold":         ("ew", None, "never"),
  "EW 30 coins rebal weekly":       ("ew", None, "W"),
  "50/50 BTC/cash buy & hold":      ("btcw", .5, "never"),
  "50/50 BTC/cash rebal weekly":    ("btcw", .5, "W"),
  "Momentum top5 30d weekly":       ("mom", 30, 5),
  "Momentum top5 90d weekly":       ("mom", 90, 5),
  "Trend BTC > 50d SMA":            ("trend", 50),
  "Trend BTC > 200d SMA":           ("trend", 200),
}
CR_GRID = {"bh-btc": ("bh1", "BTCUSDT")}
for n in [20, 30, 50, 75, 100, 150, 200]: CR_GRID[f"trend{n}"] = ("trend", n)
for L in [7, 14, 30, 60, 90]:
    for k in [3, 5, 10]: CR_GRID[f"mom{L}-top{k}"] = ("mom", L, k)
for w in [.25, .5, .75]: CR_GRID[f"btc{int(w*100)}-cash-W"] = ("btcw", w, "W")
for f in ["never", "M", "W"]: CR_GRID[f"ew-{f}"] = ("ew", None, f)

# real-data arrays
cols_ = cols; orig_ = orig
PXr = px_c.values[None]; Rr = np.nan_to_num(CR.values)[None]
sma_real = {n: btc_long.rolling(n).mean().reindex(px_c.index).values for n in [20, 30, 50, 75, 100, 150, 200]}
Re = ER.values[None]

