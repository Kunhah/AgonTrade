"""Does the grid bot make money in choppy markets?

Grid paths come from AgonTrade_Bot's grid_backtest, which runs the real trading/grid.rs functions on
HOURLY bars (`--bar-hours 1`) for 35 coins at ±5/10/20/40%. Hourly bars capture many more of the
back-and-forth fills that a grid harvests than the daily bars used in round 2. Settings: 21 lines,
restart when price leaves the band, maker fee 10 bps (Binance spot base rate; 2 bps also shown),
plus 5 bps taker on each restart.

"Choppy" = low efficiency ratio (ER): |net price change over 30 days| / sum of |daily changes|.
ER near 0 means price moved a lot but went nowhere; near 1 means it went straight in one direction.
Labels per coin, per day:
  trailing  ER of the 30 days up to yesterday's close. Known in advance, so a bot could act on it.
  forward   ER of the next 30 days. Hindsight: "if you knew the next month would be choppy".
Chop buckets use fixed ER cut-offs (the panel's terciles, printed). Each day's grid return is
compared with holding the same coin that day, and with 0 (cash).
"""
import glob, os, pickle
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = pd.Timestamp("2022-02-01"), pd.Timestamp("2026-03-31")


def load(dirname):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "cache", dirname, "*.csv"))):
        sym, w = os.path.basename(f)[:-4].rsplit("_w", 1)
        g = pd.read_csv(f)
        t = g.t.where(g.t < 1e14, g.t // 1000)
        g.index = pd.to_datetime(t, unit="ms")
        d = g.resample("D").last()
        r = d.equity.pct_change()
        h = d.close.pct_change()
        rows.append(pd.DataFrame({"sym": sym, "width": int(w), "r": r, "h": h}))
    return pd.concat(rows)


def er(close, n=30):
    net = (close - close.shift(n)).abs()
    path = close.diff().abs().rolling(n).sum()
    return net / path


def main():
    D = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))["c"].resample("D").last()
    lab = []
    for s in D.columns:
        c = D[s].dropna()
        e = er(c)
        lab.append(pd.DataFrame({"sym": s, "er_trail": e.shift(1), "er_fwd": e.shift(-30),
                                 "trend": np.where(c.shift(1) >= c.rolling(200).mean().shift(1), "up", "down")},
                                index=c.index))
    L = pd.concat(lab).rename_axis("date").reset_index()
    cut = L.loc[(L.date >= START) & (L.date <= END), "er_trail"].quantile([1 / 3, 2 / 3]).values
    print(f"choppy: 30-day efficiency ratio <= {cut[0]:.2f}; trending: > {cut[1]:.2f}\n")

    def bucket(x):
        return np.select([x <= cut[0], x <= cut[1]], ["choppy", "mixed"], "trending")

    hi = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))["c"].resample("D").max()
    lo = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))["c"].resample("D").min()
    rng = pd.concat([pd.DataFrame({"sym": s, "trail_range": (hi[s].rolling(30).max().shift(1) / lo[s].rolling(30).min().shift(1) - 1)})
                     for s in hi.columns]).rename_axis("date").reset_index()
    export = dict(caution="Hourly-bar spot grid, 35 coins, 2022-02..2026-03. Descriptive and in-sample; a hypothesis, not an edge.",
                  choppy_er_max=round(float(cut[0]), 4), trending_er_min=round(float(cut[1]), 4), runs={})
    for dirname, fee in (("grid_hourly", "10 bps maker"), ("grid_hourly_fee2", "2 bps maker")):
        P = load(dirname).rename_axis("date").reset_index()
        P = P.merge(L, on=["date", "sym"], how="left")
        P = P[(P.date >= START) & (P.date <= END)].dropna(subset=["r", "h", "er_trail"])
        P["chop_trail"] = bucket(P.er_trail)
        P["chop_fwd"] = np.where(P.er_fwd.isna(), None, bucket(P.er_fwd.fillna(0)))
        P = P.merge(rng, on=["date", "sym"], how="left")
        for w, x in P.groupby("width"):
            band = 2 * w / 100
            def st(y):
                return dict(ann_return=round(y.r.mean() * 365, 4), hold_ann_return=round(y.h.mean() * 365, 4),
                            excess=round((y.r - y.h).mean() * 365, 4), up_days=round((y.r > 0).mean(), 3), n=int(len(y)))
            rec = dict(overall=st(x), coins_positive=int((x.groupby("sym").r.mean() > 0).sum()), coins=int(x.sym.nunique()),
                       chop_known={k: st(y) for k, y in x.groupby("chop_trail")},
                       chop_hindsight={k: st(y) for k, y in x.dropna(subset=["chop_fwd"]).groupby("chop_fwd")},
                       last30_range_within_band=st(x[x.trail_range <= band]), last30_range_wider=st(x[x.trail_range > band]),
                       btc=st(x[x.sym == "BTCUSDT"]))
            export["runs"][f"{fee.split()[0]}bps_maker_w{w}"] = rec
        print(f"==================== grid on HOURLY bars, {fee} ====================")
        print(f"{'width':>6s} {'overall':>9s} {'hold':>7s} {'coins +':>8s} | "
              f"{'choppy (known)':>16s} {'mixed':>16s} {'trending':>16s} | {'choppy (hindsight)':>18s} {'trending (hindsight)':>20s}")
        for w, x in P.groupby("width"):
            per_coin = x.groupby("sym").r.mean()
            line = f"±{w:>4d}% {x.r.mean() * 365:+9.1%} {x.h.mean() * 365:+7.1%} {(per_coin > 0).sum():4d}/{len(per_coin):<3d} |"
            for col, keys in (("chop_trail", ["choppy", "mixed", "trending"]), ("chop_fwd", ["choppy", "trending"])):
                for k in keys:
                    y = x[x[col] == k]
                    line += f" {y.r.mean() * 365:+7.1%} ({(y.r - y.h).mean() * 365:+5.0%})"
                line += " |" if col == "chop_trail" else ""
            print(line)
        print("  (cells: grid annualized return, and in brackets the difference vs holding the same coin)\n")
        if fee == "10 bps maker":
            x = P[P.width == 10]
            print("  ±10% grid by chop x the coin's trend (known in advance), annualized:")
            for (c, t), y in x.groupby(["chop_trail", "trend"]):
                print(f"    {c:9s} {t:5s} grid {y.r.mean() * 365:+7.1%}  hold {y.h.mean() * 365:+7.1%}  "
                      f"up days {(y.r > 0).mean():.0%}  coin-days {len(y)}")
            print()
            x = P[(P.width == 10) & (P.chop_fwd == "choppy")]
            print(f"  hindsight-choppy days, ±10% grid: positive on {(x.groupby('sym').r.mean() > 0).sum()}/{x.sym.nunique()} coins; "
                  f"share of all coin-days choppy (known): {(P[P.width == 10].chop_trail == 'choppy').mean():.0%}")
            daily_bar = pd.read_csv(os.path.join(HERE, "results", "catalog_gate_round2.csv"))
            for w in (10, 20, 40):
                dm = daily_bar[daily_bar.strategy == f"grid_{w}"].cagr.median()
                hm = P[P.width == w].groupby("sym").r.mean().median() * 365
                print(f"  bar size effect ±{w}%: daily bars median-coin CAGR {dm:+.1%}  vs hourly bars median-coin mean return {hm:+.1%}/yr")
            print()
    _dump(export)


def _dump(export):
    import json
    json.dump(export, open(os.path.join(HERE, "results", "grid_hourly_conditions.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
