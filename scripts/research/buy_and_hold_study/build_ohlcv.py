"""Build hourly + daily OHLCV (close/high/low/quote-volume) caches from AgonTrade_Bot/past_data/*/5m.
Writes cache/hourly.pkl and cache/daily.pkl (dict of DataFrames keyed by field, columns = symbols).
Cache is git-ignored; rerun this to rebuild (~1-2 min)."""
import glob, os, sys
import pandas as pd

ROOT = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/past_data"
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")


def load_symbol(d):
    parts = []
    for f in sorted(glob.glob(f"{d}/*.csv")):
        df = pd.read_csv(f, header=None, usecols=[0, 2, 3, 4, 7], names=["t", "h", "l", "c", "qv"], dtype={"t": "str"})
        df = df[pd.to_numeric(df.t, errors="coerce").notna()]
        t = df.t.astype("int64")
        t = t.where(t < 1e14, t // 1000)                      # Binance spot files switched to microseconds
        df.index = pd.to_datetime(t.values, unit="ms")
        parts.append(df[["h", "l", "c", "qv"]].astype(float))
    df = pd.concat(parts)
    return df[~df.index.duplicated()].sort_index()


def agg(df, rule):
    return df.resample(rule).agg({"h": "max", "l": "min", "c": "last", "qv": "sum"}).dropna(subset=["c"])


def main():
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, ".gitignore"), "w") as f:
        f.write("*\n")
    H, D = {}, {}
    for d in sorted(glob.glob(f"{ROOT}/*USDT/5m")):
        sym = d.split("/")[-2]
        df = load_symbol(d)
        H[sym], D[sym] = agg(df, "1h"), agg(df, "1D")
        print(sym, D[sym].index.min().date(), D[sym].index.max().date(), file=sys.stderr)
    for name, src in (("hourly", H), ("daily", D)):
        out = {k: pd.DataFrame({s: v[k] for s, v in src.items()}) for k in ("h", "l", "c", "qv")}
        pd.to_pickle(out, os.path.join(CACHE, f"{name}.pkl"))


if __name__ == "__main__":
    main()
