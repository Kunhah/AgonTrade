"""Do regimes last long enough for the Agon AI strategist to switch on them?

Two regime labels reach the strategist:
  A. "conditions" regime (strategy_conditions.json, conditions.py): BTC daily close vs 200-day average
     x BTC 30-day realized vol vs its 2022-26 median. The per-regime returns the AI reads come from this.
  B. "live" regime (crate::regime::classify_current, strategist.rs regime_label): last 168 hourly bars of the
     bot's coin, Wilder ADX(14) >= 22 -> trending (bull/bear by the 168h price change), else choppy split by
     168h realized vol >= 85%.

Auto-switch guardrails (StrategistPrefs default): a review every 12h, 2 consecutive reviews recommending the
same switch, 72h cooldown, at most 4 switches per 30 days. Grading at 7 and 30 days.

Questions
  1. How long do regime spells last (sampled at the 12h review cadence)?
  2. When the AI is first ALLOWED to act (2nd consecutive review showing the new regime), how much of the
     spell is left? How often does it end inside the 72h cooldown (AI locked into a stale switch), and how
     often does it outlive the 7d / 30d grading horizon?
  3. Is there duration dependence (does surviving longer make a spell more likely to continue)? A memoryless
     (geometric) spell means waiting for confirmation buys nothing.
  4. The per-regime edges in strategy_conditions.json join each day's regime label to the SAME day's return.
     How much of each edge survives when the label is lagged 1 day (known before the day starts), and when it
     is lagged to the point the AI could actually act?
Descriptive and in-sample (2022-02..2026-03 for the edges, ..2026-07 BTC for persistence). Not a gate test.
"""
import os, pickle, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
END = pd.Timestamp("2026-03-31")
REVIEW_H, CONFIRM, COOLDOWN_H = 12, 2, 72


# ---------------------------------------------------------------- labels
def conditions_regime(btc_daily):
    ma = btc_daily.rolling(200).mean()
    vol = np.log(btc_daily).diff().rolling(30).std() * np.sqrt(365)
    vthr = float(vol.loc["2022-02-01":END].median())
    trend = np.where(btc_daily >= ma, "bull", "bear")
    vv = np.where(vol >= vthr, "high", "low")
    lab = pd.Series([f"{a}/{b}" for a, b in zip(trend, vv)], index=btc_daily.index)
    lab[ma.isna() | vol.isna()] = np.nan
    return lab, vthr


def adx_wilder(h, l, c, period=14):
    """Exact port of regime.rs compute_adx_wilder (window-local init, mean of last `period` DX)."""
    n = len(c)
    tr_s = p_s = m_s = 0.0
    dx = []
    for i in range(1, n):
        tr = max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        up, dn = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm = up if (up > dn and up > 0) else 0.0
        mdm = dn if (dn > up and dn > 0) else 0.0
        if i <= period:
            tr_s += tr; p_s += pdm; m_s += mdm
        else:
            tr_s = tr_s - tr_s / period + tr
            p_s = p_s - p_s / period + pdm
            m_s = m_s - m_s / period + mdm
            if tr_s > 0:
                pdi, mdi = 100 * p_s / tr_s, 100 * m_s / tr_s
                s = pdi + mdi
                dx.append(100 * abs(pdi - mdi) / s if s > 0 else 0.0)
    if not dx:
        return np.nan
    return float(np.mean(dx[-period:]))


def live_regime(h, l, c, step=REVIEW_H, win=168):
    """Live classifier evaluated every `step` hours on the trailing `win` bars."""
    c = c.dropna()
    h, l = h.reindex(c.index), l.reindex(c.index)
    H, L, Cv = h.values, l.values, c.values
    out_t, out_r = [], []
    for e in range(win, len(Cv) + 1, step):
        sl = slice(e - win, e)
        hh, ll, cc = H[sl], L[sl], Cv[sl]
        if np.isnan(hh).any() or np.isnan(ll).any():
            continue
        adx = adx_wilder(hh, ll, cc)
        lr = np.diff(np.log(cc))
        vol = lr.std() * np.sqrt(8760)  # population std, as in regime.rs
        if adx >= 22:
            r = "bull_trending" if cc[-1] >= cc[0] else "bear_trending"
        else:
            r = "choppy_high_vol" if vol >= 0.85 else "choppy_low_vol"
        out_t.append(c.index[e - 1]); out_r.append(r)
    return pd.Series(out_r, index=pd.DatetimeIndex(out_t))


# ---------------------------------------------------------------- spell analysis
def spells(lab):
    """Run-length encode a label series sampled on a regular grid -> DataFrame(regime, start, n_steps)."""
    lab = lab.dropna()
    v = lab.values
    brk = np.r_[True, v[1:] != v[:-1]]
    starts = np.flatnonzero(brk)
    ends = np.r_[starts[1:], len(v)]
    df = pd.DataFrame({"regime": v[starts], "start": lab.index[starts], "n": ends - starts})
    # first and last spells are censored (we don't see their true start/end)
    df["censored"] = False
    df.loc[df.index[[0, -1]], "censored"] = True
    return df


def timing_table(sp, step_h):
    """Per regime: spell lengths, and what is left once the AI may act (after CONFIRM reviews)."""
    rows = []
    sp = sp[~sp.censored]
    for reg, g in list(sp.groupby("regime")) + [("ALL", sp)]:
        dur_h = g.n * step_h
        # the AI sees the new label at review 1 and may act at review CONFIRM, i.e. (CONFIRM-1) steps later;
        # it then holds for whatever is left of the spell
        acted = g[g.n >= CONFIRM]
        left_h = (acted.n - (CONFIRM - 1)) * step_h - step_h / 2  # mid-step: switch lands between reviews
        rows.append(dict(
            regime=reg, spells=len(g),
            median_days=np.median(dur_h) / 24, mean_days=dur_h.mean() / 24,
            share_time_in_spells_ge_7d=float(dur_h[dur_h >= 7 * 24].sum() / dur_h.sum()),
            never_actionable=float((g.n < CONFIRM).mean()),
            left_median_days=np.median(left_h) / 24 if len(acted) else np.nan,
            ends_in_cooldown=float((left_h < COOLDOWN_H).mean()) if len(acted) else np.nan,
            outlives_7d=float((left_h >= 7 * 24).mean()) if len(acted) else np.nan,
            outlives_30d=float((left_h >= 30 * 24).mean()) if len(acted) else np.nan,
        ))
    return pd.DataFrame(rows).set_index("regime")


def hazard(sp, step_h, ages_days=(0.5, 1, 2, 3, 5, 7, 14, 30)):
    """P(spell ends in the next step | it has lasted `age`). Flat = memoryless."""
    sp = sp[~sp.censored]
    n = sp.n.values
    out = {}
    for a in ages_days:
        k = int(round(a * 24 / step_h))
        alive = n >= k
        if alive.sum() < 10:
            continue
        out[a] = (float((n[alive] == k).mean()), int(alive.sum()))
    return out


def transition_matrix(lab):
    lab = lab.dropna()
    m = pd.crosstab(lab.values[:-1], lab.values[1:], normalize="index")
    return m


# ---------------------------------------------------------------- edge capture
def edge_capture(mkt_lab, panels, lags):
    """Excess-vs-hold by regime with the label lagged by `lag` days (0 = as in strategy_conditions.json)."""
    rows = []
    for name, P in panels.items():
        for lag in lags:
            lab = mkt_lab.shift(lag)
            Q = P.join(lab.rename("reg"), how="left").dropna(subset=["reg"])
            for reg, x in Q.groupby("reg"):
                ex = (x.r - x.h)
                rows.append(dict(strategy=name, lag=lag, regime=reg, excess=ex.mean() * 365,
                                 ret=x.r.mean() * 365, n=len(x)))
    return pd.DataFrame(rows)


def build_panels(C):
    """Same daily strategy/hold returns that conditions.py uses (subset that carries regime claims)."""
    import catalog_gate_round2 as r2
    import catalog_gate_round3 as r3
    import profit_gate as pg
    from conditions import daily
    D = C.resample("D").last()
    work = os.path.join(HERE, "cache", "round2_paths")
    names = ("drawdown_shield", "composite", "donchian_480_240", "bull_regime", "grid_20")
    panel = {k: [] for k in names + ("daily_ma200", "funding_fade", "carry_live")}
    for sym in C.columns:
        coin = r2.load_coin(sym, work, C)
        if coin is None:
            continue
        for name in names:
            x = coin[name]
            off = pd.Timedelta(hours=1) if x["ppy"] == 8760 else pd.Timedelta(0)
            panel[name].append(pd.DataFrame({"r": daily(x["r"], x["t"] + off),
                                             "h": daily(x["h"], x["t"] + off), "sym": sym}))
        full = D[sym].dropna().loc[:END]
        st = r3.signal(full.values, 200, 0)
        eq, _ = r3.replay(full.values, st)
        panel["daily_ma200"].append(pd.DataFrame({"r": pd.Series(eq, index=full.index).pct_change().iloc[201:],
                                                  "h": full.pct_change().iloc[201:], "sym": sym}))

    def price(s):
        p = pg.perp_hourly(s)
        b = C[s].dropna()
        return b if p is None else p.combine_first(b)
    pool_h = D[pg.POOL].pct_change().mean(1)
    for k, r in {"funding_fade": pd.concat([pg.fade_symbol(s, price(s))[0] for s in pg.POOL], axis=1).fillna(0).mean(1),
                 "carry_live": pg.carry_pool(pg.POOL, C)[0]}.items():
        r = r.loc["2022-02-01":END]
        panel[k].append(pd.DataFrame({"r": r, "h": pool_h.reindex(r.index), "sym": "BTC+ETH"}))
    return {k: pd.concat(v).sort_index().loc["2022-02-01":END].dropna(subset=["r", "h"]) for k, v in panel.items()}


def main():
    d = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))
    C, Hh, Ll = d["c"], d["h"], d["l"]
    D = C.resample("D").last()
    pd.set_option("display.width", 200, "display.max_columns", 20, "display.precision", 3)

    # ---- A. conditions regime (daily) ----
    labA, vthr = conditions_regime(D["BTCUSDT"].dropna())
    labA = labA.loc["2022-02-01":]
    # daily label, reviewed every 12h -> two reviews see the same daily label; the AI may act at the 2nd
    # review of the first day = 12h after the label is published. Model it on a 12h grid.
    labA12 = labA.reindex(pd.date_range(labA.index[0], labA.index[-1] + pd.Timedelta(hours=12), freq="12h")).ffill()
    spA = spells(labA12)
    print(f"=== A. conditions regime (BTC 200d trend x 30d vol >= {vthr:.0%}), {labA.index[0].date()}..{labA.index[-1].date()} ===")
    print(timing_table(spA, 12).to_string(float_format=lambda x: f"{x:.2f}"))
    print("\nhazard P(ends next 12h | age days):", {k: f"{v[0]:.3f} (n={v[1]})" for k, v in hazard(spA, 12).items()})
    print("\ndaily transition matrix (row = today, col = tomorrow):")
    print(transition_matrix(labA).to_string(float_format=lambda x: f"{x:.3f}"))

    # ---- B. live classifier, every 12h, all coins ----
    print("\n=== B. live classifier (168h ADX14>=22 / vol>=85%), every 12h ===")
    allsp = []
    labs = {}
    for sym in C.columns:
        lb = live_regime(Hh[sym], Ll[sym], C[sym])
        if len(lb) < 50:
            continue
        labs[sym] = lb
        s = spells(lb); s["sym"] = sym
        allsp.append(s)
    spB = pd.concat(allsp)
    print("BTC only:")
    spBtc = spB[spB.sym == "BTCUSDT"]
    print(timing_table(spBtc, 12).to_string(float_format=lambda x: f"{x:.2f}"))
    print(f"\nall {spB.sym.nunique()} coins pooled:")
    print(timing_table(spB, 12).to_string(float_format=lambda x: f"{x:.2f}"))
    print("\nhazard (all coins) P(ends next 12h | age days):", {k: f"{v[0]:.3f} (n={v[1]})" for k, v in hazard(spB, 12).items()})
    print("\nBTC 12h transition matrix:")
    print(transition_matrix(labs["BTCUSDT"]).to_string(float_format=lambda x: f"{x:.3f}"))
    flips = np.mean([(lb.values[1:] != lb.values[:-1]).sum() / (len(lb) / 730) for lb in labs.values()])
    print(f"\nmean label changes per coin per year: {flips:.0f}")

    # ---- edge capture for A ----
    print("\n=== Per-regime excess vs hold (annualized) by label lag (strategy_conditions.json uses lag 0) ===")
    panels = build_panels(C)
    lags = (0, 1, 2, 5)
    E = edge_capture(labA.loc[:END], panels, lags)
    tab = E.pivot_table(index=["strategy", "regime"], columns="lag", values="excess")
    n = E[E.lag == 0].set_index(["strategy", "regime"]).n
    tab["n_days"] = n
    print(tab.to_string(float_format=lambda x: f"{x:+.0%}" if abs(x) < 50 else f"{x:.0f}"))
    # spread between best and worst regime per strategy: what an oracle switcher would exploit
    spread = E.groupby(["strategy", "lag"]).excess.agg(lambda s: s.max() - s.min()).unstack()
    print("\nbest-minus-worst regime excess spread (the room a regime switcher has), by lag:")
    print(spread.to_string(float_format=lambda x: f"{x:+.0%}"))
    # placebo: circularly shift the regime labels by a random 90+ days (keeps persistence and regime mix, breaks
    # any link to returns), lag 1. How big are spreads and per-regime excess from noise alone?
    rng = np.random.default_rng(20261124)
    lab1 = labA.loc[:END]
    nlab = len(lab1)
    reps = 200
    plac = {k: [] for k in panels}
    for _ in range(reps):
        sh = int(rng.integers(90, nlab - 90))
        fake = pd.Series(np.roll(lab1.values, sh), index=lab1.index)
        Ef = edge_capture(fake, panels, (1,))
        for k, g in Ef.groupby("strategy"):
            plac[k].append(dict(spread=g.excess.max() - g.excess.min(), maxabs=g.excess.abs().max()))
    print(f"\nplacebo ({reps} random circular shifts of the label, lag 1): real lag-1 spread vs placebo")
    for k in panels:
        p = pd.DataFrame(plac[k])
        real = float(spread.loc[k, 1])
        print(f"  {k:18s} real {real:+.0%}   placebo median {p.spread.median():+.0%}  95th {p.spread.quantile(.95):+.0%}"
              f"   share placebo >= real {(p.spread >= real).mean():.2f}")

    # waiting longer: if the AI only acts once a conditions regime has lasted k days, what is left?
    spA_u = spA[~spA.censored]
    print("\nconditions regime: act only after the spell has lasted k days -> remaining days")
    for k in (1, 3, 5, 7, 10):
        steps = int(k * 24 / 12)
        g = spA_u[spA_u.n > steps]
        left = (g.n - steps) * 12 / 24
        print(f"  k={k:2d}: {len(g):2d}/{len(spA_u)} spells reach it, share of regime-days after the wait "
              f"{left.sum() / (spA_u.n.sum() * 0.5):.0%}, remaining median {left.median():.1f}d, "
              f">=7d {(left >= 7).mean():.0%}, >=30d {(left >= 30).mean():.0%}")

    out = os.path.join(HERE, "results")
    E.to_csv(os.path.join(out, "regime_persistence_edges.csv"), index=False)
    pd.concat([spA.assign(classifier="A_conditions", sym="BTCUSDT"), spB.assign(classifier="B_live")]).to_csv(
        os.path.join(out, "regime_persistence_spells.csv"), index=False)


if __name__ == "__main__":
    main()
