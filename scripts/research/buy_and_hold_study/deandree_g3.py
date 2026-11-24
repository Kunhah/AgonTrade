"""Re-run G3 (random timing) with 2,000 shuffles for the DEANDREE rules that hit the 500-shuffle floor.

With 500 shuffles the smallest possible p is 1/501, which becomes 0.112 after x56 Bonferroni, above the
0.10 bar, so those rules could not pass. Here 4 independent batches of 500 are pooled (2,000 draws),
giving a floor of 56/2001 = 0.028. G1/G2 are unchanged (see deandree.py).
"""
import json, os, pickle
import numpy as np
import pandas as pd
import catalog_gate as cg
import deandree as dn

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = ["price_over_ma30d_EMA", "ma20d_slope_EMA", "price_over_ma30d_LRC", "xma_5d40d_HMA", "price_over_ma30d_HMA",
         "price_over_ma30d_WMA", "price_over_ma30d_SuperSmoother", "price_over_ma30d_WVMA",
         "bb_breakout_3d_SuperSmoother", "bb_breakout_5d_LRC", "regression_slope_10d"]
N_TESTS, BATCHES = 56, 4


def main():
    d = pickle.load(open(os.path.join(HERE, "cache", "hourly.pkl"), "rb"))
    C, QV = d["c"].loc[:dn.END], d["qv"].loc[:dn.END]
    inputs = {r: [] for r in RULES}
    for sym in C.columns:
        s = C[sym].dropna()
        if len(s) < 60 * dn.D1:
            continue
        c, v = s.values, QV[sym].reindex(s.index).fillna(0).values + 1e-9
        rules = dn.hourly_rules(c, v)
        warm = 40 * dn.D1
        if len(c) - warm < 365 * dn.D1:
            continue
        for r in RULES:
            inputs[r].append((c[warm:], rules[r][warm:]))
    cg.FEE, cg.R = dn.FEE, 500
    out = {}
    for r in RULES:
        rule_dd, rand = None, []
        for b in range(BATCHES):
            rng = np.random.default_rng(100 + b)
            rd, rr = [], []
            for cc, ss in inputs[r]:
                a, bb = cg.random_timing(cc, ss, ss.astype(float), rng)
                rd.append(a[0]); rr.append(bb)
            rule_dd = np.mean(rd)
            rand.append(np.mean(rr, axis=0))
        rnd = np.concatenate(rand)
        p = (1 + (rnd <= rule_dd).sum()) / (len(rnd) + 1)
        out[r] = dict(p_raw=p, p_adj=min(1.0, p * N_TESTS), rule_dd=rule_dd, rand_median=float(np.median(rnd)))
        print(f"{r:32s} avg worst loss {rule_dd:.1%} vs random {np.median(rnd):.1%}  raw p {p:.4f}  adj p {out[r]['p_adj']:.3f}  "
              f"{'PASS G3' if out[r]['p_adj'] < 0.10 else 'FAIL G3'}", flush=True)
    path = os.path.join(HERE, "results", "deandree_conditions.json")
    js = json.load(open(path))
    for r, v in out.items():
        js["rules"][r]["gate"]["g3_p_adj"] = round(v["p_adj"], 3)
        g = js["rules"][r]["gate"]
        g["verdict"] = "PASS" if g["g1"] >= 0.75 and g["g2"] >= 0.75 and v["p_adj"] < 0.10 else "FAIL"
        g["g3_note"] = "2,000 pooled shuffles (deandree_g3.py)"
    json.dump(js, open(path, "w"), indent=1)


if __name__ == "__main__":
    main()
