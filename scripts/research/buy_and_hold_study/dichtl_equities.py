"""Part 2A: replicate Dichtl (2018) on NASDAQ (monthly, 1976-2026) and test his winners after publication.

Families (monthly signals, long index or cash, decided at month end, held next month):
  SEA  : all 4,095 calendar-month masks (in/out of stocks per calendar month)
  TECH : MA s-l (s=1,2,3 x l=9,12 + s=1 x l=10,24,36,48) and MOM m (1..48) - 18 rules (no volume: FRED has none)
  FUND : rolling-180-month OLS predicting next-month excess return from TBL(2y yield), LTY(10y), TMS(10y-2y),
         RVOL(12m vol); plus FC (mean of the 4 forecasts) and KSF (all 4 together). Invest if forecast >= 0.
Cost: 25 bps per unit traded (Dichtl), with a 10 bps check. Cash = 2-year Treasury yield.
"""
import itertools, numpy as np, pandas as pd
from engine import load_equities, fred
from spa import spa_both, fmt

B = 2000
BLOCK = 2          # Dichtl: q = 0.5 -> mean block 2 months

ER = load_equities()
mret = (1 + ER).groupby(ER.index.to_period("M")).prod() - 1
mret = mret.iloc[1:-1] if mret.index[-1].to_timestamp("M") > ER.index[-1] else mret.iloc[1:]
nq_r, cash_r = mret.NASDAQ.values, mret.Cash.values
months = mret.index
px = np.cumprod(1 + nq_r)
y10 = fred("DGS10").resample("ME").last().reindex(months.to_timestamp("M")).values / 100
y2 = fred("DGS2").resample("ME").last().reindex(months.to_timestamp("M")).values / 100
n = len(months)


def net(sig, cost, r=nq_r, c=cash_r):
    """sig[t] = stock weight chosen at end of month t, earned in month t+1. Returns (n,) with NaN before start."""
    sig = np.asarray(sig, float)
    pos = np.r_[np.nan, sig[:-1]]                     # position held during month t
    prev = np.r_[np.nan, pos[:-1]]
    turn = np.abs(pos - np.nan_to_num(prev, nan=0.0))
    out = pos * r + (1 - pos) * c - cost * turn
    return out


def sma(x, k):
    return pd.Series(x).rolling(k).mean().values


def tech_signals():
    S = {}
    for s, l in [(1, 9), (1, 12), (2, 9), (2, 12), (3, 9), (3, 12), (1, 10), (1, 24), (1, 36), (1, 48)]:
        a, b = sma(px, s), sma(px, l)
        S[f"MA{s}-{l}"] = np.where(np.isnan(b), np.nan, (a >= b).astype(float))
    for m in [1, 3, 6, 9, 12, 24, 36, 48]:
        lag = np.r_[np.full(m, np.nan), px[:-m]]
        S[f"MOM{m}"] = np.where(np.isnan(lag), np.nan, (px >= lag).astype(float))
    return S


def fund_signals(window=180):
    ex = np.log1p(nq_r) - np.log1p(cash_r)
    rvol = pd.Series(ex).rolling(12).std().values
    X = {"TBL": y2, "LTY": y10, "TMS": y10 - y2, "RVOL": rvol}
    F = {k: np.full(n, np.nan) for k in list(X) + ["KSF"]}
    for t in range(window + 12, n):
        lo = t - window
        yv = ex[lo + 1:t + 1]                                   # returns t-window+1..t
        for k, x in X.items():
            xv = x[lo:t]                                        # predictors one month earlier
            A = np.c_[np.ones(window), xv]
            beta = np.linalg.lstsq(A, yv, rcond=None)[0]
            F[k][t] = beta[0] + beta[1] * x[t]
        A = np.c_[np.ones(window), np.column_stack([X[k][lo:t] for k in X])]
        beta = np.linalg.lstsq(A, yv, rcond=None)[0]
        F["KSF"][t] = beta[0] + beta[1:] @ np.array([X[k][t] for k in X])
    F["FC"] = np.mean([F[k] for k in X], axis=0)
    return {k: np.where(np.isnan(v), np.nan, (v >= 0).astype(float)) for k, v in F.items()}


MONTHS = "JFMAMJJASOND"


def sea_name(mask):
    out = [MONTHS[i] if (mask >> i) & 1 else "." for i in range(12)]
    return "SEA[" + "".join(out) + "]"                 # letter = in stocks that month, '.' = cash


def sea_matrix(cost):
    """(n, 4095) net returns of every calendar mask except all-in (= buy & hold)."""
    masks = np.array([[(m >> i) & 1 for i in range(12)] for m in range(4095)], float)  # 0..4094 ; 4095=all in
    cal = months.month.values - 1                                  # calendar month of month t
    pos = masks[:, cal].T                                          # (n, 4095) position during month t
    prev = np.r_[pos[-1:] * 0 + pos[0:1], pos[:-1]]
    prev[0] = 0
    turn = np.abs(pos - prev)
    R = pos * nq_r[:, None] + (1 - pos) * cash_r[:, None] - cost * turn
    names = [sea_name(m) for m in range(4095)]
    return R, names


def window(a, lo, hi):
    m = (months >= pd.Period(lo, "M")) & (months <= pd.Period(hi, "M"))
    return a[m] if a.ndim == 1 else a[m, :]


def ann(r):
    r = r[~np.isnan(r)]
    eq = np.cumprod(1 + r)
    cagr = eq[-1] ** (12 / len(r)) - 1
    return cagr, eq / np.maximum.accumulate(eq) - 1


def describe(r, c):
    cagr, dd = ann(r)
    ex = r - c
    return f"CAGR {cagr:6.1%}  Sharpe(ann) {ex.mean() / ex.std() * np.sqrt(12):5.2f}  MaxDD {dd.min():6.1%}"


def run_family(label, R, names, bench, rf):
    r1, r2 = spa_both(bench, R, names, rf=rf, B=B, block=BLOCK)
    print(fmt(label, r1, r2))
    return r1, r2


def main():
    tech, fund = tech_signals(), fund_signals()
    periods = [("1981-07", "2026-05", "Full 1981-2026"),
               ("2000-01", "2014-12", "Dichtl crisis window 2000-2014"),
               ("1981-07", "2014-12", "Up to Dichtl's sample end, 1981-2014"),
               ("2015-01", "2026-05", "AFTER the paper 2015-2026")]
    print(f"NASDAQ monthly {months[0]}..{months[-1]}  (price only; cash = 2y Treasury)\n")
    for cost in (0.0025, 0.0010):
        print(f"================ cost {cost * 1e4:.0f} bps per unit traded ================")
        S_R, S_names = sea_matrix(cost)
        T_R = np.column_stack([net(v, cost) for v in tech.values()]); T_names = list(tech)
        F_R = np.column_stack([net(v, cost) for v in fund.values()]); F_names = list(fund)
        bh = net(np.ones(n), 0.0)
        for lo, hi, lab in periods:
            print(f"\n-- {lab} --")
            b, c = window(bh, lo, hi), window(cash_r, lo, hi)
            print(f"  Buy & hold: {describe(b, c)}")
            ok_t = ~np.isnan(window(T_R, lo, hi)).any(1)
            Tw, Sw = window(T_R, lo, hi)[ok_t], window(S_R, lo, hi)[ok_t]
            bt, ct = b[ok_t], c[ok_t]
            run_family("Calendar (4,095 rules) vs B&H", Sw, S_names, bt, ct)
            run_family("Technical (18 rules) vs B&H", Tw, T_names, bt, ct)
            for k in ["MA1-10", "MA2-12", "MA1-9", "MOM12"]:
                print(f"    {k:8s} {describe(window(T_R[:, T_names.index(k)], lo, hi)[ok_t], ct)}")
            for k, nm in [("Sell in May", "SEA[JFMA......ND]"), ("Sept swoon", "SEA[JFMAMJJA.OND]")]:
                # calendar rules: the letters mark months held in stocks
                print(f"    {k:8s} {describe(Sw[:, S_names.index(nm)], ct)}")
            Fw = window(F_R, lo, hi)
            ok_f = ~np.isnan(Fw).any(1)
            if ok_f.sum() > 60:
                run_family(f"Rates/vol models (6) vs B&H [{ok_f.sum()}m]", Fw[ok_f], F_names, b[ok_f], c[ok_f])
        if cost == 0.0025:
            S_R25, T_R25 = S_R, T_R

    # ---- Pre-registered test: Dichtl's named winners, evaluated ONLY on data after his sample (2015+) ----
    print("\n================ Dichtl's published winners, out-of-sample 2015-01..2026-05 (25 bps) ================")
    print("  (pre-registered by the paper, so no multiple-testing correction is needed)")
    cost = 0.0025
    b, c = window(net(np.ones(n), 0), "2015-01", "2026-05"), window(cash_r, "2015-01", "2026-05")
    print(f"  {'Buy & hold':28s} {describe(b, c)}")
    picks = {"MA1-9 (best 2000-14)": tech["MA1-9"], "MA2-12 (best 1931-2014)": tech["MA2-12"],
             "MA1-12": tech["MA1-12"], "MA1-10 (Faber)": tech["MA1-10"], "MOM12": tech["MOM12"]}
    cal = months.month.values  # calendar month of month t; position for month t+1 decided at t
    nxt = np.r_[cal[1:], (cal[-1] % 12) + 1]
    picks["Sell in May (cash May-Oct)"] = (~np.isin(nxt, [5, 6, 7, 8, 9, 10])).astype(float)
    picks["September swoon (cash Sep)"] = (nxt != 9).astype(float)
    for k, sig in picks.items():
        r = window(net(sig, cost), "2015-01", "2026-05")
        r1, r2 = spa_both(b, r[:, None], [k], rf=c, B=B, block=BLOCK)
        print(f"  {k:28s} {describe(r, c)}   p(return)={r1['consistent']:.2f} p(Sharpe)={r2['consistent']:.2f}")

    # ---- Same winners on the S&P 500 (FRED, price only, 2016-2026) ----
    sp = fred("SP500").dropna().resample("ME").last()
    spr = sp.pct_change().dropna()
    spm = spr.index.to_period("M")
    common = spm.intersection(months)
    sr = spr[spm.isin(common)].values
    cr = cash_r[np.isin(months, common)]
    spx = np.cumprod(1 + sr)
    print(f"\n================ Same winners on the S&P 500, {common[0]}..{common[-1]} (price only, 25 bps) ================")
    def sp_sig(s, l):
        a, bb = sma(spx, s), sma(spx, l)
        return np.where(np.isnan(bb), np.nan, (a >= bb).astype(float))
    sb = net(np.ones(len(sr)), 0, sr, cr)
    ok = ~np.isnan(sp_sig(2, 12))
    print(f"  {'Buy & hold':28s} {describe(sb[ok][1:], cr[ok][1:])}")
    for k, (s, l) in {"MA1-9": (1, 9), "MA2-12": (2, 12), "MA1-12": (1, 12), "MA1-10": (1, 10)}.items():
        r = net(sp_sig(s, l), cost, sr, cr)
        print(f"  {k:28s} {describe(r[ok][1:], cr[ok][1:])}")


if __name__ == "__main__":
    main()
