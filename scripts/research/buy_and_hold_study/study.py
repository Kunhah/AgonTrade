import pandas as pd, numpy as np, json
M = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/past_data/macro"

def fred(name):
    s = pd.read_csv(f"{M}/{name}.csv", index_col=0, parse_dates=True).iloc[:,0]
    return pd.to_numeric(s, errors="coerce")

def simulate(R, target_fn, rebal_mask, cost, ppy):
    """R: DataFrame of per-period simple returns (NaN = not tradable).
    target_fn(i) -> target weights (array) decided at close of period i using data <= i.
    Trades at close i; earns R[i+1...]. cost = one-way cost per unit traded."""
    Rv = np.nan_to_num(R.values); T, N = Rv.shape
    w = np.zeros(N); eq = np.ones(T); turn = 0.0
    for i in range(T):
        if i > 0:
            g = w * (1 + Rv[i]); tot = g.sum() + (1 - w.sum())  # residual = 0% cash
            eq[i] = eq[i-1] * tot; w = g / tot
        if rebal_mask[i]:
            tgt = target_fn(i)
            if tgt is not None:
                tr = np.abs(tgt - w).sum(); turn += tr
                eq[i] *= (1 - cost * tr); w = tgt.copy()
    years = (T - 1) / ppy
    return pd.Series(eq, index=R.index), turn / years

def stats(eq, ppy, rf=None):
    r = eq.pct_change().dropna(); yrs = len(r) / ppy
    cagr = eq.iloc[-1] ** (1/yrs) - 1
    vol = r.std() * np.sqrt(ppy)
    ex = r - (rf.reindex(r.index).fillna(0) if rf is not None else 0)
    sharpe = ex.mean() / r.std() * np.sqrt(ppy)
    dd = (eq / eq.cummax() - 1).min()
    return dict(CAGR=cagr, Vol=vol, Sharpe=sharpe, MaxDD=dd, Multiple=eq.iloc[-1]/eq.iloc[0])

# ================= EQUITIES / BONDS =================
nq = fred("NASDAQCOM").dropna()
y10 = fred("DGS10").reindex(nq.index).ffill() / 100
y2 = fred("DGS2").reindex(nq.index).ffill() / 100
df = pd.DataFrame({"nq": nq, "y10": y10, "y2": y2}).dropna()
df = df[df.index >= "1976-07-01"]
# 10y par bond total return: bought at yesterday's yield (coupon), repriced at today's yield
def par_price(c, y, n=20):
    v = (1 + y/2) ** -n
    return c/y * (1 - v) + v
yp, yt = df.y10.shift(1), df.y10
bond_r = par_price(yp, yt) - 1 + yp / 252
cash_r = df.y2.shift(1) / 252
ER = pd.DataFrame({"NASDAQ": df.nq.pct_change(), "Bond10y": bond_r, "Cash": cash_r}).iloc[1:]
idx = ER.index
month_end = pd.Series(idx, index=idx).groupby(idx.to_period("M")).transform("max").values == idx.values
q_end = month_end & np.isin(idx.month, [3,6,9,12])
y_end = month_end & (idx.month == 12)
first = np.zeros(len(idx), bool); first[0] = True
nq_px = df.nq.reindex(idx)
me_px = nq_px[month_end]
cash_cum = (1 + ER.Cash).cumprod()
me_cash = cash_cum[month_end]

W = lambda a, b, c: np.array([a, b, c], float)
eq_cost = 0.0005
def sma_sig(i):
    d = idx[i]; hist = me_px[me_px.index <= d]
    if len(hist) < 10: return W(0,0,1)
    return W(1,0,0) if hist.iloc[-1] > hist.iloc[-10:].mean() else W(0,0,1)
def tsmom_sig(i):
    d = idx[i]; hist = me_px[me_px.index <= d]; ch = me_cash[me_cash.index <= d]
    if len(hist) < 13: return W(0,0,1)
    return W(1,0,0) if hist.iloc[-1]/hist.iloc[-13] > ch.iloc[-1]/ch.iloc[-13] else W(0,0,1)
def sma_bond(i):
    w = sma_sig(i); return W(1,0,0) if w[0] else W(0,1,0)

eq_strats = {
  "Buy & hold 100% NASDAQ":        (lambda i: W(1,0,0), first),
  "60/40 buy & hold (never rebal)": (lambda i: W(.6,.4,0), first),
  "60/40 rebalanced monthly":      (lambda i: W(.6,.4,0), month_end | first),
  "60/40 rebalanced quarterly":    (lambda i: W(.6,.4,0), q_end | first),
  "60/40 rebalanced yearly":       (lambda i: W(.6,.4,0), y_end | first),
  "Trend: 10-mo SMA, else cash":   (sma_sig, month_end | first),
  "Trend: 10-mo SMA, else bonds":  (sma_bond, month_end | first),
  "TS momentum 12-mo, else cash":  (tsmom_sig, month_end | first),
}
bb = (1+ER.Bond10y).prod()**(252/len(ER))-1; cb = (1+ER.Cash).prod()**(252/len(ER))-1
print(f"SANITY bond10y CAGR {bb:.3%}, cash CAGR {cb:.3%}, bond-stock corr {ER.NASDAQ.corr(ER.Bond10y):.2f}")
eq_res, eq_curves = {}, {}
for k, (fn, mask) in eq_strats.items():
    e, to = simulate(ER, fn, mask, eq_cost, 252)
    s = stats(e, 252, ER.Cash); s["Turnover/yr"] = to; eq_res[k] = s; eq_curves[k] = e
eq_tab = pd.DataFrame(eq_res).T
# by decade
dec = {}
for k, e in eq_curves.items():
    row = {}
    for a, b in [("1976","1979"),("1980","1989"),("1990","1999"),("2000","2009"),("2010","2019"),("2020","2026")]:
        s = e[a:b]; yrs = len(s)/252
        row[f"{a}s" if a!="1976" else "1976-79"] = (s.iloc[-1]/s.iloc[0])**(1/yrs)-1
    dec[k] = row
dec_tab = pd.DataFrame(dec).T
# drawdown episodes
episodes = {"Dot-com 2000-02": ("2000-03-01","2002-10-31"), "GFC 2007-09": ("2007-10-01","2009-03-31"),
            "2022 bear": ("2021-11-01","2022-12-31")}
epi = pd.DataFrame({k: {n: e[a:b].iloc[-1]/e[a:b].iloc[0]-1 for n,(a,b) in episodes.items()} for k,e in eq_curves.items()}).T

# ================= CRYPTO =================
px = pd.read_csv("crypto_daily.csv", index_col=0, parse_dates=True)
px = px[(px.index >= "2022-01-01") & (px.index <= "2026-03-31")]
CR = px.pct_change().iloc[1:]
px = px.iloc[1:]
cidx = CR.index; cols = list(CR.columns); N = len(cols)
orig = [c for c in cols if px[c].iloc[:5].notna().all()]  # present from day 1
oi = np.array([c in orig for c in cols])
ci = {c: j for j, c in enumerate(cols)}
S0 = 90
c_first = np.zeros(len(cidx), bool); c_first[S0] = True
live = np.arange(len(cidx)) >= S0
daily = live.copy()
weekly = ((cidx.dayofweek == 6) & live) | c_first
monthly = (pd.Series(cidx).groupby(cidx.to_period("M")).transform("max").values == cidx.values) & live | c_first
cc = 0.001  # 10 bps per side

def one(sym, w=1.0):
    v = np.zeros(N); v[ci[sym]] = w; return v
def ew_orig(i):
    v = np.zeros(N); v[oi] = 1/oi.sum(); return v
def pair(a, b, wa=.5):
    v = np.zeros(N); v[ci[a]] = wa
    if b: v[ci[b]] = 1-wa
    return v
pxv = px.values
def xs_mom(look, k, top=True):
    def f(i):
        if i < look: return np.zeros(N)
        r = pxv[i]/pxv[i-look] - 1
        ok = ~np.isnan(r)
        if ok.sum() < 2*k: return np.zeros(N)
        order = np.argsort(np.where(ok, r, np.nan if top else np.nan))
        valid = [j for j in np.argsort(r) if ok[j]]
        pick = valid[-k:] if top else valid[:k]
        v = np.zeros(N); v[pick] = 1/k; return v
    return f
cb = fred("CB_BTC").dropna()
btc_long = pd.concat([cb[cb.index < px.index[0]], px["BTCUSDT"]])
sma = {n: btc_long.rolling(n).mean().reindex(px.index).values for n in (50,100,200)}
btc = px["BTCUSDT"].values
def trend_btc(n):
    def f(i):
        return one("BTCUSDT") if btc[i] > sma[n][i] else np.zeros(N)
    return f

cr_strats = {
  "BTC buy & hold":                      (lambda i: one("BTCUSDT"), c_first),
  "ETH buy & hold":                      (lambda i: one("ETHUSDT"), c_first),
  f"Equal-weight {len(orig)} coins, buy & hold": (ew_orig, c_first),
  f"Equal-weight {len(orig)} coins, rebal monthly": (ew_orig, monthly),
  f"Equal-weight {len(orig)} coins, rebal weekly":  (ew_orig, weekly),
  f"Equal-weight {len(orig)} coins, rebal daily":   (ew_orig, daily),
  "50% BTC / 50% cash, buy & hold":     (lambda i: pair("BTCUSDT", None), c_first),
  "50% BTC / 50% cash, rebal weekly":   (lambda i: pair("BTCUSDT", None), weekly),
  "50% BTC / 50% ETH, buy & hold":      (lambda i: pair("BTCUSDT","ETHUSDT"), c_first),
  "50% BTC / 50% ETH, rebal weekly":    (lambda i: pair("BTCUSDT","ETHUSDT"), weekly),
  "Momentum: top 5 by 30d return, weekly":  (xs_mom(30, 5), weekly),
  "Momentum: top 5 by 90d return, weekly":  (xs_mom(90, 5), weekly),
  "Momentum: bottom 5 by 30d (losers), weekly": (xs_mom(30, 5, top=False), weekly),
  "Trend: BTC if > 50d SMA, else cash":  (trend_btc(50), daily),
  "Trend: BTC if > 100d SMA, else cash": (trend_btc(100), daily),
  "Trend: BTC if > 200d SMA, else cash": (trend_btc(200), daily),
}
cr_res, cr_curves = {}, {}
for k, (fn, mask) in cr_strats.items():
    e, to = simulate(CR, fn, mask, cc, 365)
    e = e.iloc[S0:]; s = stats(e, 365); s["Turnover/yr"] = to*len(CR)/(len(CR)-S0); cr_res[k] = s; cr_curves[k] = e
cr_tab = pd.DataFrame(cr_res).T
# yearly crypto
cy = pd.DataFrame({k: e.groupby(e.index.year).apply(lambda s: s.iloc[-1]/s.iloc[0]-1) for k, e in cr_curves.items()}).T

# cost sensitivity for EW rebal & momentum
sens = {}
for c in [0, 0.0005, 0.001, 0.002, 0.005]:
    row = {}
    for k in [f"Equal-weight {len(orig)} coins, rebal daily", f"Equal-weight {len(orig)} coins, rebal weekly", "Momentum: top 5 by 30d return, weekly"]:
        fn, mask = cr_strats[k]; e, _ = simulate(CR, fn, mask, c, 365); row[k] = stats(e.iloc[S0:],365)["CAGR"]
    sens[f"{c*1e4:.0f} bps"] = row
sens_tab = pd.DataFrame(sens)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
fmt = lambda t: t.to_string(float_format=lambda x: f"{x:8.3f}")
print("EQUITIES", ER.index[0].date(), "->", ER.index[-1].date()); print(fmt(eq_tab))
print("\nCAGR BY DECADE"); print(fmt(dec_tab))
print("\nCRASH EPISODES (total return)"); print(fmt(epi))
print("\nCRYPTO", CR.index[S0].date(), "->", CR.index[-1].date(), "orig coins:", len(orig)); print(fmt(cr_tab))
print("\nCRYPTO BY YEAR"); print(fmt(cy))
print("\nCOST SENSITIVITY (CAGR)"); print(fmt(sens_tab))

# save curves for charting
pd.DataFrame(eq_curves).resample("ME").last().to_csv("eq_curves_monthly.csv")
pd.DataFrame(cr_curves).resample("W").last().to_csv("cr_curves_weekly.csv")
for n, t in [("eq_tab",eq_tab),("dec_tab",dec_tab),("epi",epi),("cr_tab",cr_tab),("cy",cy),("sens",sens_tab)]: t.to_csv(f"{n}.csv")
