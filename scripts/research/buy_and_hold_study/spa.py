"""Hansen (2005) Superior Predictive Ability test, as used by Dichtl (2018).

H0: no model beats the benchmark. Bootstrap = Politis-Romano stationary bootstrap.
Returns the consistent p-value plus Hansen's lower (liberal) and upper (conservative) bounds.
"""
import numpy as np
from engine import stationary_bootstrap


def _boot_means(d, B, block, rng):
    n = d.shape[0]
    idx = stationary_bootstrap(n, B, block, rng)            # (B, n)
    C = np.zeros((B, n))
    for b in range(B):
        C[b] = np.bincount(idx[b], minlength=n)
    return C @ d / n                                          # (B, m)


def spa(L0, L, B=2000, block=10, seed=0):
    """L0: (n,) benchmark loss. L: (n, m) model losses (lower = better)."""
    rng = np.random.default_rng(seed)
    d = L0[:, None] - L
    n, m = d.shape
    dbar = d.mean(0)
    boot = _boot_means(d, B, block, rng)
    omega = np.sqrt(n) * boot.std(0)
    omega[omega == 0] = 1e-12
    t = np.sqrt(n) * dbar / omega
    T = max(t.max(), 0.0)
    thr = -np.sqrt(omega ** 2 / n * 2 * np.log(np.log(n)))
    mu = {"upper": np.zeros(m), "lower": np.minimum(dbar, 0), "consistent": dbar * (dbar <= thr)}
    out = {}
    for k, mk in mu.items():
        Tb = np.maximum((np.sqrt(n) * (boot - dbar + mk) / omega).max(1), 0)
        # T == 0 means no model beat the benchmark in-sample: no evidence against H0
        out[k] = 1.0 if T == 0 else float((Tb > T).mean())
    j = int(t.argmax())
    tj = max(t[j], 0.0)
    out.update(best=int(dbar.argmax()), most_sig=j, t=float(t[j]),
               # p-value of the most significant model on its own (ignores the search)
               naive_p=1.0 if tj == 0 else float(((boot[:, j] - dbar[j]) * np.sqrt(n) / omega[j] > tj).mean()))
    return out


def spa_both(bench, models, names, rf=None, B=2000, block=10, seed=0):
    """bench: (n,) simple returns; models: (n, m) simple returns; rf: (n,) or None.
    Loss 1 = -log return (mean return). Loss 2 = -excess return / its std (Sharpe)."""
    rf = np.zeros(len(bench)) if rf is None else rf
    r1 = spa(-np.log1p(bench), -np.log1p(models), B, block, seed)
    ex0, ex = bench - rf, models - rf[:, None]
    sd = ex.std(0)
    keep = sd > 1e-12
    r2 = spa(-ex0 / ex0.std(), -(ex[:, keep] / sd[keep]), B, block, seed)
    kn = [n for n, k in zip(names, keep) if k]
    for r, nm in ((r1, names), (r2, kn)):
        r["best_name"], r["sig_name"] = nm[r["best"]], nm[r["most_sig"]]
    return r1, r2


def fmt(label, r1, r2):
    def one(tag, r):
        return (f"  {label:34s} {tag:6s} SPA p={r['consistent']:.3f} (lower {r['lower']:.3f}, upper {r['upper']:.3f})"
                f"  best={r['best_name']}  most-sig={r['sig_name']} t={r['t']:.2f} naive p={r['naive_p']:.3f}")
    return one("return", r1) + "\n" + one("sharpe", r2)
