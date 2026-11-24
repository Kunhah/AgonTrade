"""Part 4: a PROFIT gate for the two market-neutral strategies, and in what conditions they make money.

Replays the live bots' rules on the raw Binance CSVs (AgonTrade_Bot/past_data). This is the
"execution-faithful re-audit" STRATEGY_RESEARCH_FINDINGS.md asks for:

FUNDING FADE (trading/funding_fade.rs + engine.rs process_funding_fade_for_bot, default config)
  * Checks once an hour. z = z-score of the latest settled funding rate within its last 30
    settlements (sample std; same as research::ic::align_funding).
  * Gate = 0.50-quantile of |z| over the last 1,000 settlements, recomputed daily; it needs 100 or
    more settlements, otherwise nothing trades.
  * If flat and |z| >= gate: open dir = -sign(z) at the hour's close (short when longs are crowded).
    Close at the first hourly check 24h or more later; it can reopen on the same check.
  * Pool: BTC + ETH, equal sleeves at 1x.
  * Costs: 5 bps taker per side (10 bps round trip, as the bot books). ALSO the perp funding
    payments made or received while holding, which the bot's paper ledger leaves out.
CASH-AND-CARRY (trading/funding_yield.rs + engine.rs process_cash_carry_for_bot, min_funding_rate = 0)
  * Checks once an hour. Holds long spot + short perp on every pool coin whose latest settled
    funding rate is >= 0, splitting the notional equally across them.
  * Collects funding at each settlement. Pays 10 bps spot taker + 5 bps perp taker on every change
    in a leg's size.
  * Basis P&L (perp vs spot) is included where perp prices exist (BTC/ETH/SOL, 2022-01..2026-03).
  * Return is on capital = spot notional + an equal 1x perp margin.
  * Pool: BTC + ETH.

THE PROFIT GATE (fixed before running; a strategy must pass all three):
  P1 Makes money: mean daily net return > 0, one-sided stationary-bootstrap p < 0.025
     (0.05 / 2 strategies; 10-day blocks; 2022-02..2026-03).
  P2 Consistent: net profit in at least 4 of 5 back-to-back periods.
  P3 Survives costs: still a positive mean at double the fees.
A late check (BTC/ETH, 2026-04..07, untouched) and the "when does it profit" breakdowns are
descriptive only.
"""
import glob, os, pickle
import numpy as np
import pandas as pd
from engine import stationary_bootstrap

HERE = os.path.dirname(os.path.abspath(__file__))
PAST = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/past_data"
END = pd.Timestamp("2026-03-31 23:00")
LATE_END = pd.Timestamp("2026-07-31 23:00")
H = 3_600_000
SPOT_FEE, PERP_FEE = 0.0010, 0.0005
POOL = ["BTCUSDT", "ETHUSDT"]
B, BLOCK = 5000, 10


def load_funding(sym):
    f = pd.read_csv(f"{PAST}/{sym}/funding/{sym}-funding.csv")
    t = (f.fundingTime_ms // 1000 * 1000).values  # strip the ms jitter (…006)
    return t.astype(np.int64), f.fundingRate.values.astype(float)


def perp_hourly(sym):
    path = os.path.join(HERE, "cache", f"perp_hourly_{sym}.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    files = sorted(glob.glob(f"{PAST}/{sym}/perp_5m/*.csv"))
    if not files:
        return None
    cols = ["open_time", "open", "high", "low", "close"]
    parts = []
    for f in files:  # some monthly files have no header row
        d = pd.read_csv(f, header=None, usecols=range(5), names=cols)
        d = d[pd.to_numeric(d.open_time, errors="coerce").notna()].astype(float)
        parts.append(d)
    df = pd.concat(parts)
    df["open_time"] = df.open_time.astype(np.int64)
    t = df.open_time.where(df.open_time < 1e14, df.open_time // 1000)
    s = pd.Series(df.close.values, index=pd.to_datetime(t, unit="ms")).sort_index()
    s = s[~s.index.duplicated()].resample("h").last().dropna()
    s.to_pickle(path)
    return s


def zscores(rates, w=30):
    s = pd.Series(rates)
    m, sd = s.rolling(w, min_periods=2).mean(), s.rolling(w, min_periods=2).std()
    z = (s - m) / sd
    z[(sd == 0)] = 0.0
    return z.values


def fade_symbol(sym, px, fee_mult=1.0, end=END, include_funding=True, keep_same=False):
    """Hourly replay for one sleeve. px: hourly CLOSE series indexed by hour OPEN. Returns daily P&L (sleeve = 1)."""
    ft, fr = load_funding(sym)
    z_ev = zscores(fr)
    px = px.loc[:end]
    now_ms = (px.index.astype("int64") // 10**6 + H).values  # decision at the hour's close
    prices = px.values
    last_ev = np.searchsorted(ft, now_ms, side="right") - 1
    fee = PERP_FEE * fee_mult
    pnl = np.zeros(len(prices))
    gate, gate_day = np.inf, -1
    pos = None  # (dir, entry_ms, entry_price)
    trades = []
    for i in range(len(prices)):
        l, p, now = last_ev[i], prices[i], now_ms[i]
        if l < 0:
            continue
        day = now // 86_400_000
        if day != gate_day:
            lo = max(0, l - 999)
            a = np.abs(z_ev[lo:l + 1]); a = a[np.isfinite(a)]
            gate = np.quantile(a, 0.5) if len(a) >= 100 else np.inf
            gate_day = day
        if pos is not None:
            d, e_ms, e_p = pos
            pnl[i] += d * (p - prices[i - 1]) / e_p                       # mark to market
            k = np.searchsorted(ft, now_ms[i - 1], side="right"), np.searchsorted(ft, now, side="right")
            for j in range(*k) if include_funding else ():                # settlements this hour
                pnl[i] += -d * fr[j] * p / e_p
            z_now = z_ev[l]
            same = keep_same and np.isfinite(z_now) and z_now != 0 and abs(z_now) >= gate and -np.sign(z_now) == d
            if now - e_ms >= 24 * H and same:   # variant: still signalled the same way -> keep, no round trip
                pos = (d, now, e_p)
            elif now - e_ms >= 24 * H:
                pnl[i] -= fee * p / e_p
                trades.append(dict(entry=pd.Timestamp(e_ms, unit="ms"), dir=d, ret=None))
                pos = None
        z = z_ev[l]
        if pos is None and np.isfinite(z) and z != 0 and abs(z) >= gate:
            pos = (-np.sign(z), now, p)
            pnl[i] -= fee
    idx = px.index + pd.Timedelta(hours=1)
    return pd.Series(pnl, index=idx).resample("D").sum(), trades


def carry_pool(pool, spot, fee_mult=1.0, end=END, mode="live"):
    """Hourly replay of the carry book. Returns daily P&L on capital (= spot notional + 1x perp margin)."""
    F = {s: load_funding(s) for s in pool}
    P = {s: perp_hourly(s) for s in pool}
    idx = spot.loc[:end].index
    now_ms = (idx.astype("int64") // 10**6 + H).values
    N = {s: 0.0 for s in pool}
    pnl = np.zeros(len(idx))
    held = np.zeros(len(idx))
    for s in pool:
        F[s] = (*F[s], np.searchsorted(F[s][0], now_ms, side="right") - 1)
    sp = {s: spot[s].reindex(idx).ffill().values for s in pool}
    pp = {s: (P[s].reindex(idx).ffill().values if P[s] is not None else None) for s in pool}
    for i in range(1, len(idx)):
        for s in pool:
            if N[s] > 0:
                if pp[s] is not None and np.isfinite(pp[s][i]) and np.isfinite(pp[s][i - 1]):
                    pnl[i] += N[s] * ((sp[s][i] / sp[s][i - 1] - 1) - (pp[s][i] / pp[s][i - 1] - 1))
                ft, fr, last = F[s]
                for j in range(last[i - 1] + 1, last[i] + 1):
                    pnl[i] += N[s] * fr[j]
        def rate(s):
            return F[s][1][F[s][2][i]] if F[s][2][i] >= 0 else np.nan
        if mode == "live":          # the bot: hold while the latest rate >= 0
            elig = [s for s in pool if rate(s) >= 0 and np.isfinite(sp[s][i])]
        elif mode == "always":      # never switch: hold every coin all the time
            elig = [s for s in pool if np.isfinite(sp[s][i]) and F[s][2][i] >= 0]
        else:                       # "avg7": hold while the 7-day average rate >= 0
            elig = []
            for s in pool:
                ft_, fr_, last_ = F[s]
                if last_[i] >= 20 and np.isfinite(sp[s][i]) and fr_[last_[i] - 20:last_[i] + 1].mean() >= 0:
                    elig.append(s)
        target = {s: (1.0 / len(elig) if s in elig else 0.0) for s in pool}
        for s in pool:
            dn = abs(target[s] - N[s])
            if dn > 1e-12:
                pnl[i] -= dn * (SPOT_FEE + PERP_FEE) * fee_mult
                N[s] = target[s]
        held[i] = sum(N.values())
    out = pd.Series(pnl / 2.0, index=idx + pd.Timedelta(hours=1)).resample("D").sum()
    return out, pd.Series(held, index=idx).resample("D").mean()


def p_positive(r, rng):
    """One-sided bootstrap p-value that the mean daily return is <= 0."""
    x = r.values
    idx = stationary_bootstrap(len(x), B, BLOCK, rng)
    bm = x[idx].mean(1) - x.mean()
    return float((bm >= x.mean()).mean())


def describe(r):
    eq = (1 + r).cumprod()
    dd = (1 - eq / eq.cummax()).max()
    return dict(ann=r.mean() * 365, sharpe=r.mean() / r.std() * np.sqrt(365) if r.std() > 0 else 0, dd=dd,
                total=eq.iloc[-1] - 1, pos_days=(r > 0).mean())


def gate(name, r, r2x, rng):
    r = r.loc["2022-02-01":END.normalize()]
    r2x = r2x.loc["2022-02-01":END.normalize()]
    n = len(r)
    folds = [r.iloc[k * n // 5:(k + 1) * n // 5] for k in range(5)]
    p = p_positive(r, rng)
    pos_folds = sum(f.sum() > 0 for f in folds)
    d = describe(r)
    ok = p < 0.025 and pos_folds >= 4 and r2x.mean() > 0
    print(f"== {name}: {'PASS' if ok else 'FAIL'} ==")
    print(f"  P1 return {d['ann']:+.1%}/yr, Sharpe {d['sharpe']:.2f}, bootstrap p={p:.4f} (need < 0.025)")
    print(f"  P2 profitable folds {pos_folds}/5: " + ", ".join(
        f"{f.index[0]:%Y-%m}..{f.index[-1]:%Y-%m} {f.sum():+.1%}" for f in folds))
    print(f"  P3 at double fees: {r2x.mean() * 365:+.1%}/yr")
    print(f"  worst drawdown {d['dd']:.1%}, total {d['total']:+.1%}, profitable days {d['pos_days']:.0%}")
    return ok


def conditions(name, r, btc_daily, fund_daily):
    """When does it profit? Mean annualized return by bucket (2022-02..2026-03)."""
    r = r.loc["2022-02-01":END.normalize()]
    df = pd.DataFrame({"r": r})
    sma = btc_daily.rolling(200).mean()
    df["trend"] = np.where(btc_daily.reindex(df.index) >= sma.reindex(df.index), "BTC above 200d avg (bull)",
                           "BTC below 200d avg (bear)")
    df.loc[sma.reindex(df.index).isna().values, "trend"] = "n/a"
    vol = np.log(btc_daily).diff().rolling(30).std() * np.sqrt(365)
    v = vol.reindex(df.index)
    df["vol"] = np.where(v >= v.median(), "BTC volatility high", "BTC volatility low")
    fd = fund_daily.reindex(df.index).ffill()
    q = fd.quantile([1 / 3, 2 / 3])
    df["fund"] = np.select([fd <= q.iloc[0], fd <= q.iloc[1]], ["funding low", "funding mid"], "funding high")
    df["year"] = df.index.year.astype(str)
    print(f"\n-- {name}: when does it profit? (annualized mean return, share of days, profitable days) --")
    for col in ("year", "trend", "vol", "fund"):
        g = df.groupby(col).r
        for k, x in g:
            if k == "n/a":
                continue
            print(f"  {k:28s} {x.mean() * 365:+7.1%}/yr   {len(x) / len(df):4.0%} of days   {(x > 0).mean():4.0%} up days")


def main():
    spot = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))["c"]
    btc_daily = spot["BTCUSDT"].resample("D").last()
    ft, fr = load_funding("BTCUSDT")
    fund_daily = pd.Series(fr, index=pd.to_datetime(ft, unit="ms")).resample("D").mean().rolling(7).mean() * 3 * 365
    rng = np.random.default_rng(0)

    def price(s):
        p = perp_hourly(s)
        base = spot[s].dropna()
        return base if p is None else p.combine_first(base)  # perp where available, spot otherwise

    # ---- Funding fade, BTC+ETH ----
    sleeves = {s: fade_symbol(s, price(s)) for s in POOL}
    fade = pd.concat([v[0] for v in sleeves.values()], axis=1).fillna(0).mean(1)
    fade2 = pd.concat([fade_symbol(s, price(s), 2.0)[0] for s in POOL], axis=1).fillna(0).mean(1)
    # ---- Cash and carry, BTC+ETH ----
    carry, held = carry_pool(POOL, spot)
    carry2, _ = carry_pool(POOL, spot, 2.0)

    print("Profit gate - market-neutral strategies, live rules replayed from raw Binance CSVs\n")
    res = {"Funding Fade (BTC+ETH)": gate("Funding Fade (BTC+ETH)", fade, fade2, rng),
           "Cash-and-Carry (BTC+ETH)": gate("Cash-and-Carry (BTC+ETH)", carry, carry2, rng)}
    bh = spot["BTCUSDT"].resample("D").last().pct_change().loc["2022-02-01":END.normalize()]
    print(f"\n  reference: holding BTC {bh.mean() * 365:+.1%}/yr arithmetic, Sharpe {bh.mean() / bh.std() * np.sqrt(365):.2f}")
    print(f"  carry: time with legs on {(held.loc['2022-02-01':] > 0).mean():.0%} of days")
    nfund = sum(len(fade_symbol(s, price(s))[1]) for s in POOL)
    print(f"  fade: {nfund} trades in total across BTC+ETH")
    nf = pd.concat([fade_symbol(s, price(s), include_funding=False)[0] for s in POOL], axis=1).fillna(0).mean(1)
    nf = nf.loc["2022-02-01":END.normalize()]
    print(f"  fade without the funding payments (what the bot's paper ledger books): {nf.mean() * 365:+.1%}/yr "
          f"vs {fade.loc['2022-02-01':END.normalize()].mean() * 365:+.1%}/yr with them")
    conditions("Funding Fade (BTC+ETH)", fade, btc_daily, fund_daily)
    conditions("Cash-and-Carry (BTC+ETH)", carry, btc_daily, fund_daily)

    # ---- Per coin: which coins work? (descriptive) ----
    print("\n-- per coin, one-coin pools, 2022-02..2026-03 (descriptive, not gated) --")
    syms = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(f"{PAST}/*/funding"))
    rows = []
    for s in syms:
        if s not in spot.columns:
            continue
        fr_ = fade_symbol(s, price(s))[0].loc["2022-02-01":END.normalize()]
        cr_, h_ = carry_pool([s], spot)
        cr_ = cr_.loc["2022-02-01":END.normalize()]
        rows.append((s, fr_.mean() * 365, describe(fr_)["sharpe"], cr_.mean() * 365, describe(cr_)["sharpe"],
                     (h_.loc["2022-02-01":] > 0).mean()))
    print(f"  {'coin':10s} {'fade ret':>9s} {'fade Shp':>8s} {'carry ret':>9s} {'carry Shp':>9s} {'carry time on':>13s}")
    for s, a, b, c, d, e in rows:
        print(f"  {s:10s} {a:+9.1%} {b:8.2f} {c:+9.1%} {d:9.2f} {e:13.0%}")
    print(f"  coins with a positive fade: {sum(r[1] > 0 for r in rows)}/{len(rows)}; positive carry: {sum(r[3] > 0 for r in rows)}/{len(rows)}")

    # ---- Late check: 2026-04..07, BTC/ETH (spot prices; funding to 2026-08) ----
    print("\n-- late check 2026-04-01..2026-07-31 (untouched, descriptive) --")
    lf = pd.concat([fade_symbol(s, price(s), end=LATE_END)[0] for s in POOL], axis=1).fillna(0).mean(1).loc["2026-04-01":"2026-07-31"]
    lc, _ = carry_pool(POOL, spot, end=LATE_END)
    lc = lc.loc["2026-04-01":"2026-07-31"]
    lb = spot["BTCUSDT"].resample("D").last().loc["2026-03-31":"2026-07-31"]
    print(f"  Funding Fade   total {lf.sum():+.1%}  (annualized {lf.mean() * 365:+.1%})")
    print(f"  Cash-and-Carry total {lc.sum():+.1%}  (annualized {lc.mean() * 365:+.1%}; no basis data after 2026-03)")
    print(f"  holding BTC    total {lb.iloc[-1] / lb.iloc[0] - 1:+.1%}")

    print("\n-- what would have helped (descriptive variants, NOT gated: picked after seeing the results) --")
    rng2 = np.random.default_rng(5)
    for lab, r in [
        ("Fade, keep the position if the signal is unchanged",
         pd.concat([fade_symbol(s, price(s), keep_same=True)[0] for s in POOL], axis=1).fillna(0).mean(1)),
        ("Carry, never switch (hold BTC+ETH carry always)", carry_pool(POOL, spot, mode="always")[0]),
        ("Carry, switch on the 7-day average funding", carry_pool(POOL, spot, mode="avg7")[0])]:
        r = r.loc["2022-02-01":END.normalize()]
        d = describe(r)
        print(f"  {lab:52s} {d['ann']:+6.1%}/yr  Sharpe {d['sharpe']:5.2f}  worst DD {d['dd']:5.1%}  p={p_positive(r, rng2):.3f}")
        by = r.groupby(r.index.year).mean() * 365
        print("      by year: " + ", ".join(f"{y} {v:+.1%}" for y, v in by.items()))

    pd.DataFrame({"fade": fade, "carry": carry}).to_csv(os.path.join(HERE, "results", "profit_gate_daily.csv"))


if __name__ == "__main__":
    main()
