import pandas as pd, glob, os, sys
root = "/home/kunhah/Code/AgonTrade/AgonTrade_Bot/past_data"
out = {}
for d in sorted(glob.glob(f"{root}/*USDT/5m")):
    sym = d.split("/")[-2]
    parts = []
    for f in sorted(glob.glob(f"{d}/*.csv")):
        df = pd.read_csv(f, header=None, usecols=[0,4], names=["t","c"], dtype={"t":"str"})
        df = df[pd.to_numeric(df.t, errors="coerce").notna()]  # drop header rows if any
        t = df.t.astype("int64")
        t = t.where(t < 1e14, t // 1000)  # microsecond files
        s = pd.Series(df.c.astype(float).values, index=pd.to_datetime(t, unit="ms"))
        parts.append(s.resample("1D").last())
    out[sym] = pd.concat(parts).groupby(level=0).last()
    print(sym, out[sym].index.min().date(), out[sym].index.max().date(), file=sys.stderr)
pd.DataFrame(out).to_csv("crypto_daily.csv")
