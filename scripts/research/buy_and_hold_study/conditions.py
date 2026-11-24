"""When does each strategy make money? One table for every strategy tested in Parts 3-4.

Purpose: a reference for a future AI that picks strategies from external information and
indicators. Every number is DESCRIPTIVE and IN-SAMPLE (2022-2026, one market cycle). A condition
where a strategy did well is a hypothesis for that AI to test, not a proven edge.

Conditions (each day is labelled by what was KNOWN at the PREVIOUS day's close, so the label is available
before the day's return happens; until 2026-11-24 the same day's close was used, which let the day's own move
set its label and inflated every regime/funding edge, see regime_persistence.py):
  market_trend   BTC daily close vs its 200-day average: "bull" if above, "bear" if below
  market_vol     BTC 30-day realized volatility, annualized: "high" if >= the threshold below
                 (the 2022-2026 median), else "low"
  regime         market_trend x market_vol (4 states)
  funding        BTC 7-day average funding, annualized: low / mid / high terciles (thresholds saved)
  coin_trend     the coin's own close vs its own 200-day average (basket strategies only)
  coin_vol       the coin's own 30-day volatility vs its own 2022-2026 median (basket strategies only)
  year
For each strategy and condition the output gives:
  * the strategy's mean return (annualized, arithmetic)
  * buy-and-hold's mean return on the SAME coins and days
  * the difference
  * the share of up days
  * the number of days (or coin-days)
Basket strategies are averaged over the 35 coins as an equal-weight panel of coin-days.
Outputs: results/strategy_conditions.json, and a copy in AgonTrade_Bot/src/strategy_conditions.json.
"""
import json, os, pickle, shutil
import numpy as np
import pandas as pd
import catalog_gate_round2 as r2
import catalog_gate_round3 as r3
import profit_gate as pg

HERE = os.path.dirname(os.path.abspath(__file__))
END = pd.Timestamp("2026-03-31")
BOT_COPY = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/src/strategy_conditions.json"

# name in this study -> catalog template id (None = no catalog template), status in the product
STRATS = {
    "drawdown_shield": ("drawdown_shield", "shown: validated"),
    "balanced_shield": ("balanced_shield", "shown: validated"),
    "composite": ("trend_composite", "shown: validated"),
    "donchian_480_240": ("breakout_composite", "shown: validated"),
    "bull_regime": ("bull_regime_composite", "hidden: failed G3 at 15 tests"),
    "trend_200_member": ("drawdown_shield_fast", "hidden: failed G1"),
    "trend_400_member": (None, "reference: composite member"),
    "grid_10": (None, "hidden: grid bot preset not offered"),
    "grid_20": (None, "hidden: grid bot preset not offered"),
    "grid_40": (None, "hidden: grid bot preset not offered"),
    "daily_ma50": (None, "hidden: failed G3"),
    "daily_ma100": (None, "hidden: failed G3"),
    "daily_ma200": (None, "hidden: failed G3"),
    "funding_fade": ("funding_fade_majors", "shown: experimental (failed profit gate)"),
    "funding_fade_keep": (None, "variant: not built, picked after results"),
    "carry_live": (None, "cash-and-carry bot as built: failed profit gate"),
    "carry_always": (None, "variant: not built, picked after results"),
}
DESC = {
    "drawdown_shield": "Hourly close vs 400-hour average; long (vol-sized) above, cash below.",
    "balanced_shield": "100% invested above the 800-hour average, 50% below.",
    "composite": "Composite bot: 400h trend, 200h trend, bull regime, Donchian 480/240h vote; vol target 70%.",
    "donchian_480_240": "Composite bot, Donchian only: in on a 20-day high, out on a 10-day low; vol target 70%.",
    "bull_regime": "Composite bot, bull-regime only: in during a confirmed steady uptrend; vol target 70%.",
    "trend_200_member": "Composite member alone: 200-hour trend with continuous vol sizing (Fast Shield rule).",
    "trend_400_member": "Composite member alone: 400-hour trend with continuous vol sizing.",
    "grid_10": "Spot grid, 21 lines within ±10%, restarted on breach (daily bars).",
    "grid_20": "Spot grid, 21 lines within ±20%.",
    "grid_40": "Spot grid, 21 lines within ±40%.",
    "daily_ma50": "Daily close vs 50-day average; long above, cash below.",
    "daily_ma100": "Daily close vs 100-day average.",
    "daily_ma200": "Daily close vs 200-day average.",
    "funding_fade": "BTC+ETH: short when funding z is high, long when low (top-half |z|), 24h holds, plus funding.",
    "funding_fade_keep": "Funding fade that keeps the position when the signal is unchanged.",
    "carry_live": "BTC+ETH long spot / short perp while the latest funding >= 0 (bot as built), with fees.",
    "carry_always": "BTC+ETH long spot / short perp held permanently.",
}


def daily(r, t):
    return pd.Series(np.log1p(r), index=t).resample("D").sum().pipe(np.expm1)


def main():
    d = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))
    C = d["c"]
    D = C.resample("D").last()
    work = os.path.join(HERE, "cache", "round2_paths")

    # ---- market conditions (BTC) ----
    btc = D["BTCUSDT"].dropna()
    mkt = pd.DataFrame(index=btc.index)
    mkt["market_trend"] = np.where(btc >= btc.rolling(200).mean(), "bull", "bear")
    mkt.loc[btc.rolling(200).mean().isna(), "market_trend"] = np.nan
    vol = np.log(btc).diff().rolling(30).std() * np.sqrt(365)
    vthr = float(vol.loc["2022-02-01":END].median())
    mkt["market_vol"] = np.where(vol >= vthr, "high", "low")
    mkt.loc[vol.isna(), "market_vol"] = np.nan
    mkt["regime"] = mkt.market_trend + "/" + mkt.market_vol
    ft, fr = pg.load_funding("BTCUSDT")
    fund = (pd.Series(fr, index=pd.to_datetime(ft, unit="ms")).resample("D").mean().rolling(7).mean() * 3 * 365)
    fund = fund.reindex(mkt.index).ffill()
    q1, q2 = (float(x) for x in fund.loc["2022-02-01":END].quantile([1 / 3, 2 / 3]))
    mkt["funding"] = np.select([fund <= q1, fund <= q2], ["low", "mid"], "high")
    mkt.loc[fund.isna(), "funding"] = np.nan
    # known before the day starts: label day t with what was known at day t-1's close
    mkt[["market_trend", "market_vol", "regime", "funding"]] = mkt[["market_trend", "market_vol", "regime", "funding"]].shift(1)
    mkt["year"] = mkt.index.year.astype(str)

    # ---- per-coin own conditions ----
    own = {}
    for s in D.columns:
        x = D[s].dropna()
        v = np.log(x).diff().rolling(30).std() * np.sqrt(365)
        o = pd.DataFrame(index=x.index)
        o["coin_trend"] = np.where(x >= x.rolling(200).mean(), "bull", "bear")
        o.loc[x.rolling(200).mean().isna(), "coin_trend"] = np.nan
        o["coin_vol"] = np.where(v >= v.loc["2022-02-01":END].median(), "high", "low")
        o.loc[v.isna(), "coin_vol"] = np.nan
        own[s] = o.shift(1)  # known before the day starts

    # ---- daily returns per strategy per coin (panel) + matching hold ----
    panel = {k: [] for k in STRATS}
    for sym in C.columns:
        coin = r2.load_coin(sym, work, C)
        if coin is None:
            continue
        hold_h = coin["buy_and_hold"]
        hold_d = daily(hold_h["r"], hold_h["t"] + pd.Timedelta(hours=1))
        for name in ("drawdown_shield", "balanced_shield", "composite", "donchian_480_240", "bull_regime",
                     "trend_200_member", "trend_400_member", "grid_10", "grid_20", "grid_40"):
            x = coin[name]
            rd = daily(x["r"], x["t"] + (pd.Timedelta(hours=1) if x["ppy"] == 8760 else pd.Timedelta(0)))
            hd = daily(x["h"], x["t"] + (pd.Timedelta(hours=1) if x["ppy"] == 8760 else pd.Timedelta(0)))
            panel[name].append(pd.DataFrame({"r": rd, "h": hd, "sym": sym}))
        full = D[sym].dropna().loc[:END]
        for n in (50, 100, 200):
            st = r3.signal(full.values, n, 0)
            eq, _ = r3.replay(full.values, st)
            k0 = 200
            rd = pd.Series(eq, index=full.index).pct_change().iloc[k0 + 1:]
            hd = full.pct_change().iloc[k0 + 1:]
            panel[f"daily_ma{n}"].append(pd.DataFrame({"r": rd, "h": hd, "sym": sym}))

    # ---- market-neutral pools (BTC+ETH): daily, hold = equal-weight BTC/ETH ----
    def price(s):
        p = pg.perp_hourly(s)
        b = C[s].dropna()
        return b if p is None else p.combine_first(b)
    pool_h = (D[pg.POOL].pct_change().mean(1))
    pools = {
        "funding_fade": pd.concat([pg.fade_symbol(s, price(s))[0] for s in pg.POOL], axis=1).fillna(0).mean(1),
        "funding_fade_keep": pd.concat([pg.fade_symbol(s, price(s), keep_same=True)[0] for s in pg.POOL], axis=1).fillna(0).mean(1),
        "carry_live": pg.carry_pool(pg.POOL, C)[0],
        "carry_always": pg.carry_pool(pg.POOL, C, mode="always")[0],
    }
    for k, r in pools.items():
        r = r.loc["2022-02-01":END]
        panel[k].append(pd.DataFrame({"r": r, "h": pool_h.reindex(r.index), "sym": "BTC+ETH"}))

    out = dict(
        generated="2026-11-24",
        source="scripts/research/buy_and_hold_study/conditions.py (docs/STRATEGIES_VS_BUY_AND_HOLD.md section 26)",
        caution=("Descriptive, in-sample statistics from 2022-02..2026-03 (one market cycle). Each day is labelled with "
                 "conditions known at the previous day's close. At that lag no strategy's best-vs-worst regime spread "
                 "beat a random-label placebo (regime_persistence.py), so regime differences may be noise. A condition where a "
                 "strategy did well is a hypothesis, not a proven edge. Returns are arithmetic annualized means of "
                 "daily returns, net of the costs in each study. 'hold' is buy-and-hold of the same coins on the "
                 "same days; 'excess' = strategy - hold."),
        thresholds=dict(market_trend="BTC daily close vs its 200-day simple average",
                        market_vol_annualized=round(vthr, 4),
                        market_vol="BTC 30-day realized volatility (annualized, daily log returns); high if >= threshold",
                        funding_low_max_annualized=round(q1, 4), funding_mid_max_annualized=round(q2, 4),
                        funding="BTC 7-day average funding rate, annualized (rate x 3 x 365)",
                        coin_trend="coin daily close vs its own 200-day average",
                        coin_vol="coin 30-day realized volatility vs its own 2022-2026 median"),
        strategies={},
    )
    for name, frames in panel.items():
        P = pd.concat(frames).sort_index().loc["2022-02-01":END].dropna(subset=["r", "h"])
        P = P.join(mkt, how="left")
        P["coin_trend"] = np.nan
        P["coin_vol"] = np.nan
        for s in P.sym.unique():
            if s in own:
                m = P.sym == s
                o = own[s].reindex(P.index[m])
                P.loc[m, "coin_trend"] = o.coin_trend.values
                P.loc[m, "coin_vol"] = o.coin_vol.values
        tid, status = STRATS[name]
        rec = dict(template_id=tid, status=status, rule=DESC[name],
                   universe="BTC+ETH pool" if name in pools else f"{P.sym.nunique()} coins, equal-weight coin-days",
                   overall=dict(ann_return=round(P.r.mean() * 365, 4), hold_ann_return=round(P.h.mean() * 365, 4),
                                excess=round((P.r - P.h).mean() * 365, 4), up_days=round((P.r > 0).mean(), 3),
                                n=int(len(P))),
                   conditions={})
        cols = ["market_trend", "market_vol", "regime", "funding", "year"]
        if name not in pools:
            cols += ["coin_trend", "coin_vol"]
        for c in cols:
            g = {}
            for k, x in P.dropna(subset=[c]).groupby(c):
                g[str(k)] = dict(ann_return=round(x.r.mean() * 365, 4), hold_ann_return=round(x.h.mean() * 365, 4),
                                 excess=round((x.r - x.h).mean() * 365, 4), up_days=round((x.r > 0).mean(), 3),
                                 n=int(len(x)))
            rec["conditions"][c] = g
        out["strategies"][name] = rec

    gpath = os.path.join(HERE, "results", "grid_hourly_conditions.json")
    if os.path.exists(gpath):  # hourly-bar grid by choppiness and range (grid_chop.py)
        out["grid_hourly"] = json.load(open(gpath))
    dpath = os.path.join(HERE, "results", "deandree_conditions.json")
    if os.path.exists(dpath):  # DEANDREE (2020) 41 rules, out of sample (deandree.py + deandree_g3.py)
        out["deandree_41"] = json.load(open(dpath))
    path = os.path.join(HERE, "results", "strategy_conditions.json")
    json.dump(out, open(path, "w"), indent=1)
    shutil.copy(path, BOT_COPY)

    # readable summary
    print(f"thresholds: BTC vol {vthr:.0%}, funding terciles {q1:.1%} / {q2:.1%} annualized\n")
    for c in ("regime", "funding"):
        keys = sorted({k for v in out["strategies"].values() for k in v["conditions"][c]})
        print(f"{c:22s} " + " ".join(f"{k:>18s}" for k in keys))
        for name, v in out["strategies"].items():
            print(f"{name:22s} " + " ".join(
                f"{v['conditions'][c][k]['ann_return']:+8.0%} ({v['conditions'][c][k]['excess']:+5.0%})" if k in v["conditions"][c] else f"{'':>18s}"
                for k in keys))
        print()
    print("(each cell: strategy annualized return, and in brackets the difference vs holding the same coins)")


if __name__ == "__main__":
    main()
