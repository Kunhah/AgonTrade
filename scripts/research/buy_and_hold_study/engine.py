"""Vectorized segment backtester: many paths x many days x assets."""
import numpy as np, pandas as pd
M = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/past_data/macro"

def fred(name):
    s = pd.read_csv(f"{M}/{name}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return pd.to_numeric(s, errors="coerce")

def run(R, D, W, cost):
    """R: (P|1, T, N) simple returns (no NaN). D: (S,) decision-day indices, ascending.
    W: (P, S, N) target weights set at close of D[s], held (drifting) until close of D[s+1].
    Residual 1-sum(w) sits at 0%. Returns net daily returns (P, T); zero before D[0]+1."""
    P = W.shape[0]; T, N = R.shape[1], R.shape[2]; S = len(D)
    L = np.cumsum(np.log1p(R), axis=1)
    seg = np.full(T, -1)
    for s in range(S):
        seg[D[s] + 1: (D[s + 1] + 1) if s + 1 < S else T] = s
    act = np.where(seg >= 0)[0]; sa = seg[act]
    G = np.exp(L[:, act] - L[:, D[sa]])                       # growth since segment start
    Wt = W[:, sa]
    V = (Wt * G).sum(2) + (1 - Wt.sum(2))
    start = np.r_[True, sa[1:] != sa[:-1]]
    prevV = np.where(start[None], 1.0, np.concatenate([np.ones((V.shape[0], 1)), V[:, :-1]], 1))
    r = np.zeros((max(P, R.shape[0]), T)); r[:, act] = V / prevV - 1
    # turnover at each decision
    turn = np.empty((P, S)); turn[:, 0] = np.abs(W[:, 0]).sum(1)
    if S > 1:
        Ge = np.exp(L[:, D[1:]] - L[:, D[:-1]])
        Ve = (W[:, :-1] * Ge).sum(2) + (1 - W[:, :-1].sum(2))
        drift = W[:, :-1] * Ge / Ve[..., None]
        turn[:, 1:] = np.abs(W[:, 1:] - drift).sum(2)
    r[:, D] = (1 + r[:, D]) * (1 - cost * turn) - 1
    return r

def stats(r, ppy, rf=None):
    """r: (P, T) daily returns over the evaluation window. Returns dict of (P,) arrays."""
    eq = np.cumprod(1 + r, axis=1); yrs = r.shape[1] / ppy
    cagr = eq[:, -1] ** (1 / yrs) - 1
    sd = r.std(1); ex = r - (rf if rf is not None else 0)
    sharpe = np.where(sd > 0, ex.mean(1) / np.where(sd > 0, sd, 1) * np.sqrt(ppy), 0)
    peak = np.maximum.accumulate(np.concatenate([np.ones((r.shape[0], 1)), eq], 1), axis=1)[:, 1:]
    mdd = (eq / peak - 1).min(1)
    return dict(CAGR=cagr, Vol=sd * np.sqrt(ppy), Sharpe=sharpe, MaxDD=mdd)

def stationary_bootstrap(T, P, block, rng, T_src=None):
    T_src = T_src or T
    idx = np.empty((P, T), int); idx[:, 0] = rng.integers(0, T_src, P)
    new = rng.random((P, T)) < 1 / block; jump = rng.integers(0, T_src, (P, T))
    for t in range(1, T):
        idx[:, t] = np.where(new[:, t], jump[:, t], (idx[:, t - 1] + 1) % T_src)
    return idx

# ---------------- data ----------------
def load_equities():
    nq = fred("NASDAQCOM").dropna()
    y10 = fred("DGS10").reindex(nq.index).ffill() / 100
    y2 = fred("DGS2").reindex(nq.index).ffill() / 100
    df = pd.DataFrame({"nq": nq, "y10": y10, "y2": y2}).dropna()
    df = df[df.index >= "1976-07-01"]
    def par_price(c, y, n=20):
        v = (1 + y / 2) ** -n; return c / y * (1 - v) + v
    yp, yt = df.y10.shift(1), df.y10
    ER = pd.DataFrame({"NASDAQ": df.nq.pct_change(), "Bond10y": par_price(yp, yt) - 1 + yp / 252,
                       "Cash": df.y2.shift(1) / 252}).iloc[1:]
    return ER

def load_crypto():
    px = pd.read_csv("crypto_daily.csv", index_col=0, parse_dates=True)
    px = px[(px.index >= "2022-01-01") & (px.index <= "2026-03-31")]
    CR = px.pct_change().iloc[1:]; px = px.iloc[1:]
    cb = fred("CB_BTC").dropna()
    btc_long = pd.concat([cb[cb.index < px.index[0]], px["BTCUSDT"]])
    return px, CR, btc_long
