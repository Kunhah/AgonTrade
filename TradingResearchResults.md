# EpochalQuant — Trading Research Results (Master Compilation)

_Organized 2026-07-16. This file collects **five** research efforts run between 2026-05 and
2026-07 into one record. They were originally dumped end-to-end; this pass adds a table of
contents, a master verdict table, and — the reason for this revision — a **cross-cutting
analysis of which market moments each strategy actually works in**. The source documents
follow unchanged (Parts I–IV) with a pointer to the newest audit (Part V)._

> **How to read this file.** If you want the answer, read §A (master table) and §B (market
> moments) below — they synthesize everything. Parts I–V are the primary sources with the
> raw numbers, cited to files on disk.

---

## Table of Contents

- **§A — Master verdict table** (everything tested, one row each)
- **§B — ★ Market moments: when does each strategy actually work?** (the new synthesis)
- **Part I — The GPU Backtest Postmortem** (2026-05): 3.5M configs → nothing survived
- **Part II — Strategy Research Findings** (2026-06-27/28): funding fade, OFI, bandit, book
- **Part III — Strategy Registry + Drawdown-Shield development log** (2026-06-04/11)
- **Part IV — Research Report 2026-07-15**: momentum debunk, permutation test, shield validated
- **Part V — Newer-strategy audit** (2026-07-16): grid, Donchian, options VRP, market making, Polymarket

> **Note on overlap:** Part II is an older snapshot of the tracked `STRATEGY_RESEARCH_FINDINGS.md`
> (canonical copy in `EpochalQuant_Bot/`, now extended with a §7 newer-strategy audit — see Part V).
> Where a number appears twice, the tracked file is authoritative.

---

## §A — Master verdict table

Every distinct thing tested across all five efforts, with the one honest verdict and the
market regime it lives in. "Beats B&H" throughout means **risk-adjusted / drawdown**, not
"prints money" — read §B before quoting any of these.

| Strategy / signal | Verdict | Best regime | Fails in | Source |
|---|---|---|---|---|
| Directional indicator timing (EMA/MACD/RSI/Bollinger/Ichimoku) | ❌ **Disproven** — 0/400 pass a locked holdout; deflated Sharpe ≈ 0 | *none* | everywhere | Part I, III |
| Cross-sectional momentum | ❌ **Debunked** — only 1-week continuation (skip=0), Sharpe merely matches BTC-hold | *none* | any skip>0 | Part IV |
| Funding carry as a yield product | ❌ **Disproven** — ~0-to-negative net, below T-bills | *none* | everywhere | Part I, III |
| Leverage / time-of-day / month-scale regimes | ❌ **Disproven** — financing > edge; signals below cost | *none* | everywhere | Part I, III |
| **Funding fade** (fade crowded BTC/ETH funding) | ✅ **Validated** (t=3.36, net Sharpe ~1.15) — direction-agnostic | crowding **reversals** (liquidation cascades), up or down | sustained **trend, no reversal** (2025: −74%) | Part II |
| **OFI divergence filter** on the funding fade | ✅ **Validated** (t=2.75, 6/6 folds) — rescues the fade's 2025 loss (−74%→−9%) | when live flow **diverges** from the crowd (squeeze underway) | when flow still confirms the crowd | Part II |
| OFI as a standalone signal | ⚠️ **Real but sub-cost** — a taker can't pay fees on it | (feature only) | as a tradeable sleeve | Part II |
| **Drawdown Shield** (cash below slow MA + vol-target) | ✅ **Validated defense** — DD 74%→46% on 18/18 coins, 86/90 folds | **bear / crash** (+22.5 pts/fold) | strong **bull** (−28.6 pts give-back); chop (whipsaw, Sharpe↓) | Part III, IV |
| Balanced Shield (800h MA + 50% below-trend) | ✅ **Shipped (bot-only)** — keeps ~100% bull return, −18% DD | keeps up in **bull**, still trims **bear** | — (a milder shield) | Part III |
| Vol-gated mean-reversion ("Defensive") | ✅ **Survived the guard** — 28/35 alts profitable ≥4/5 folds | **down / choppy / high-vol** (buys dips) | strong **bull** (lags) | Part III |
| Adaptive re-tuning (retune monthly) | ⚠️ **Defensive only** — wins when asset falls, lags when it rises | **bear** (crash avoidance) | **bull** (lags 17pts on BTC) | Part I, III |
| Bandit capital allocator | ⚠️ **Sound but premature** — doesn't beat equal-weight OOS | (needs ≥3 rotating positive sleeves) | with only 2 good arms | Part II |
| Grid (spot mean-reversion) | ⚠️ **Weak / drawdown tool** — fails the haircut | **range** (+18.7 vs +14.2%/yr) **& downtrend** (−53 vs −194) | strong **uptrend** (sells early) | Part V |
| Donchian breakout (Turtle) | ⚠️ **Mixed / drawdown tool** — fails the haircut | **downtrend / bear** (−44 vs −194) | **range** (whipsaw); bull (lags) | Part V |
| Options VRP short-vol (put-skew condor) | ⚠️ **Unratified** — +18%/yr but 15 trades, no vol-crash in-sample | **high-IV entries** (rich premium) | a real **vol spike** (untested tail) | Part V |
| Market making (bar-driven maker) | ❌ **Fail** — negative before fees in *every* regime | *none* | everywhere | Part V |

---

## §B — ★ Market moments: when does each strategy actually work?

This is the question this revision was written to answer, and the whole archive turns out to
give **one coherent answer**.

### B.0 The master pattern (stated five different ways, by five independent efforts)

> **Every validated strategy in this universe is a defensive / bear-and-chop instrument.
> Nothing here beats a sustained bull market except holding it. The edge is DEFENSE —
> losing less when the market falls — not offense.**

This isn't a slogan; it's the measured result, reached independently by:
1. **Adaptive re-tuning** (Part I/III): wins only when the asset *fell*, lags when it *rose*, positive <50% of months.
2. **Vol-gated mean-reversion** (Part III): "WINS in down/choppy, LAGS in strong bull."
3. **The Drawdown Shield** (Part III/IV): bull folds −28.6 pts give-back, bear folds +22.5 pts save.
4. **The re-tuning + shield + MR triangulation** (Part III): "offense (beat B&H in a bull) is structurally unreachable here."
5. **The newer-strategy regime audit** (Part V): grid & Donchian beat buy&hold *only* in ranges/downtrends; both lose the bull.

Five mechanisms, one conclusion. That convergence is the strongest result in the file.

### B.1 The regime matrix

Rows = strategy; columns = market moment. ✅ = beats buy&hold (risk-adjusted or drawdown) /
works; ➖ = neutral / lags but survives; ❌ = loses or gets hurt. "Beats B&H in a bear" means
**loses less**, not profits.

| Strategy | Sustained **BULL** / uptrend | **BEAR** / crash / downtrend | **CHOP** / sideways range | **HIGH-VOL** spike |
|---|:---:|:---:|:---:|:---:|
| **Buy & hold** (benchmark) | ✅ **wins** (nothing beats it) | ❌ eats the full −75% | ➖ earns the drift | ❌ full vol |
| Drawdown Shield | ❌ lags (−29 pts give-back) | ✅ **save** (+22 pts, DD 62→25%) | ❌ whipsaw (Sharpe↓) | ✅ vol-target cuts size |
| Balanced Shield | ✅ keeps ~all upside | ➖ trims (−18% DD) | ➖ milder whipsaw | ➖ partial de-risk |
| Vol-gated mean-reversion | ❌ lags (sits out) | ✅ **makes money as asset falls** | ✅ buys dips | ✅ **gated ON** (only trades high-vol) |
| Funding fade (BTC/ETH) | ➖ ~matches (direction-agnostic) | ✅ if there's a **reversal**; ❌ if a pure trend (2025) | ✅ crowding reverts | ✅ liquidation cascades = its fuel |
| + OFI divergence filter | ➖ | ✅ **rescues the trend-failure** (−74→−9% in 2025) | ✅ | ✅ |
| Grid | ❌ sells early, caps upside | ✅ trims into the fall (−53 vs −194) | ✅ **harvests the chop** | ➖ |
| Donchian breakout | ➖ lags (enters late) | ✅ **exits to cash** (−44 vs −194) | ❌ **whipsawed** | ➖ |
| Options VRP short-vol | ➖ | ⚠️ untested (no crash in sample) | ➖ | ⚠️ collects rich premium **but tail risk** |
| Directional indicators / X-mom / carry | ❌ | ❌ | ❌ | ❌ |
| Market making | ❌ | ❌ | ❌ | ❌ |

### B.2 Per-moment playbook (what to actually run when)

- **You believe a sustained BULL is underway →** *hold* (or **Balanced Shield** to keep ~all
  the upside with a little less drawdown). Everything clever here lags a bull: the grid sells
  into it, the shield sits in cash, mean-reversion misses the run, Donchian enters late. This
  is the one regime where simplicity wins outright.
- **You fear a BEAR / crash / topping market →** this is where the whole archive earns its
  keep. **Drawdown Shield** (the validated primary), or **vol-gated mean-reversion** (makes
  money buying dips while the asset falls), or **Donchian** (exits to cash entirely). Grid
  also loses far less than holding. Adaptive re-tuning helps here too. Funding-fade *only* if
  it's a reversal, not a one-way grind — use the **OFI divergence filter** to tell the
  difference (it discards exactly the "fade into momentum" trades that caused the 2025 loss).
- **You expect CHOP / a trading range →** **grid** is the specialist (it harvests oscillation
  while a holder just sits), and **vol-gated mean-reversion** buys the dips. Avoid **Donchian**
  (whipsaw) and the plain **Drawdown Shield** (its trend gate chops in and out, hurting Sharpe).
- **High realized VOL →** vol-target sizing (inside the Shield) and vol-gated MR both *want*
  this — MR only trades when vol is above its median. Options short-vol collects the richest
  premium here, but that is also where its untested left tail lives, so it is the one to
  distrust exactly when it looks best.
- **Never, in any regime:** directional indicator timing, cross-sectional momentum, funding
  carry-as-yield, or bar-driven market making. These lose across the board (Parts I, III, V).

### B.3 The two edges that partly escape the "defense only" rule

Two findings are *not* purely defensive, and they're the most valuable in the file:

1. **The funding fade is direction-agnostic** — it profits from crowded-positioning reversals
   whether price is going up or down, so it's the one sleeve that can make money in a bull
   *and* a bear. Its single failure mode is a **sustained trend with no reversal** (2025), and
   the **OFI divergence filter** specifically closes that hole (−74%→−9%). This is why the
   fade + OFI is repeatedly called the best real lead.
2. **The multi-sleeve book** (Part II §6.3): because the fade, carry, and shield are genuinely
   uncorrelated (|corr|≤0.10), running them equal-weight gives a **smoother** product
   (Sharpe ~1, DD ~22% vs BTC-hold's ~75%) than any sleeve alone — the honest way to sell
   "crypto exposure, less pain" without claiming to beat a bull.

### B.4 Honest caveats on this synthesis

- **"Beats B&H in a bear" = loses less, not profits.** In a downtrend grid still returns
  −53%/yr and Donchian −44%/yr; they just beat holding's −194%. Frame every one of these as
  *risk reduction in the right regime*, not alpha.
- **The sample is a bearish 2022–2026 epoch.** The measured return improvements are partly
  crash-avoidance in an alt-heavy bleed; the bull give-back is the true cost and doesn't fully
  show up in this window. Do not market defense as a return upgrade.
- **Regime-switching is itself unproven.** A tempting reading is "just run the right strategy
  per regime." But Part II §2.2 measured a regime *throttle* on the shield as net timing drag,
  and the bandit allocator (Part II §2.4) couldn't beat equal-weight. Picking the regime in
  advance reliably is its own unsolved problem; a static, honest, diversified book is the safer
  bet than a clever switch.
- **Grid, Donchian, options, and market making did not clear the multiple-testing haircut**
  (Part V) — their regime wins are real *descriptions* of behavior, not ratified edges.

---

# Part I — The GPU Backtest Postmortem — How 3.5 Million Backtests Found Nothing

_Compiled 2026-07-15 from the raw run logs in `saved_results/`. Every number below is
transcribed from a file on disk; sources are cited per section._

---

## The one-paragraph version

I built a CUDA backtester and threw 3.5 million strategy configurations at 4.25 years of
crypto data on a GTX 1060. At 5-minute bars the results were noise — re-running the same
search with a different random seed produced a completely different set of "winners." At
1-hour bars the noise quieted enough to find apparent winners, and Monte Carlo agreed they
were real: DOGE +63.2% with an 11.3% drawdown, Sharpe 1.10, 67% probability of profit.
Then I locked away 20% of the data that the search had never been allowed to touch, and
tested the winners on it. **Zero of 400 winners passed. On any symbol.** The DOGE strategy
that made +63% in the search lost 42–49% on data it hadn't seen. The deflated Sharpe ratio —
which corrects for how many configurations you tried — came back at approximately zero
everywhere. The best-of-20,000 configuration was statistically indistinguishable from luck.

That is the whole story: **the search was measuring its own thoroughness, not the market.**

---

## Act 1 — 5-minute bars: the randomness that started it

**Source:** `saved_results/mtf_2026-05-30/5m_s0/`, `5m_s1/`, `5m_s2/`

I ran the identical sweep three times over 11 symbols, changing only the RNG seed that
picks which configurations to sample. If there were a real edge, the same symbols and
roughly the same parameters should survive each time. Here is what actually survived:

| RNG seed | Symbols with any surviving config |
|---|---|
| `5m_s0` | SOL, DOGE, DOT, LTC |
| `5m_s1` | SOL, DOGE, DOT, AVAX |

LTC survives on seed 0 and vanishes on seed 1. AVAX does the opposite. BTC, ETH, BNB, ADA,
XRP, and LINK produce **zero survivors on every seed**.

And the survivors that do repeat don't agree with themselves. SOL, the most "reliable"
symbol in both runs:

| | seed 0 | seed 1 |
|---|---|---|
| strategy mode | `trend_follow` | `adaptive` |
| EMA long / short | 155 / 17 | 93 / 32 |
| holdout return | +3.93% | +0.83% |
| holdout alpha | +13.95% | +10.85% |

Same data. Same method. Same symbol. Two unrelated strategies, both declared winners.

**This is what "really random" looked like.** The search wasn't finding an edge — it was
finding whatever happened to fit the noise in the sample it drew. That's why I moved to
1-hour bars: fewer bars, less microstructure noise, a fairer test.

> A note that matters for the video: 5-minute is the *storage* format. `past_data/` holds
> Binance 5m candles and everything coarser is resampled up from them. So "switching to 1h"
> wasn't new data — it was the same data, viewed less noisily.

---

## Act 2 — 1-hour bars: 500,000 configs per symbol on the GPU

**Source:** `saved_results/gpu_sweep_500k/sweep.log` (2026-05-27)

The hardware run, verbatim from the log:

```
trials=500000 segments=6 top=100

----- BTCUSDT -----
Loaded 37222 klines for BTCUSDT
Sampled 500000 configs across 6 walk-forward segments → 3000000 GPU threads
Launching kernel: grid=11719 blocks × 256 threads
Kernel finished in 656864 ms (761 configs/sec)
```

500,000 configurations × 6 walk-forward segments = **3 million GPU threads per symbol**,
~11 minutes each, 7 symbols. Configs were ranked by `min(IS_robustness, OOS_robustness)` —
a config scoring 90 in-sample and 30 out-of-sample gets scored 30, so you can't win by
overfitting one half.

**The best configuration out of 500,000 on BTC:**

| rank | score | IS mean | OOS mean | mode | worst DD |
|---|---|---|---|---|---|
| 1 | 60.11 | **+0.10%** | **+0.07%** | mean_reversion | 0.04% |

Out of half a million tries, the champion made **a tenth of a percent**. That is the sound
of no edge — the search space had been exhausted and there was nothing in it.

Meanwhile DOGE looked spectacular, and this is the trap:

| rank | score | IS mean | OOS mean | mode | worst DD |
|---|---|---|---|---|---|
| 1 | 72.66 | +20.41% | +42.19% | trend_follow | **75.74%** |
| 2 | 71.19 | +19.49% | +33.76% | adaptive | **70.93%** |

+42% out-of-sample — with a **76% drawdown**. The ranking metric didn't include drawdown at
all, so configs won by riding an 80% collapse and recovering. That was bug #1.

**The existing catalog, scored honestly** (`saved_results/robustness_baseline/results.csv`):
all 12 shipped strategies came back **FRAGILE**, every one, scores 20.0–44.5. The strategies
the product was already advertising did not survive their own robustness test.

---

## Act 3 — Monte Carlo on the winners: the false dawn

**Source:** `saved_results/honest_search_2026-05-29/SUMMARY.md`

I rebuilt the search honestly:
- **7 RNG-seed rounds × 100,000 trials × 7 symbols** = 700,000 configs per symbol
- **9 segments: 6 train / 3 holdout** — the last ~17 months reserved from ranking entirely
- Gates on the holdout: drawdown ≤ 25%, **positive alpha vs buy-and-hold**, positive return
- Survivors re-validated on a *continuous* full-history backtest + Monte Carlo, gated at
 **MC profit-probability ≥ 50%**

This is where it looked like it worked. The honest catalog:

| symbol | mode | continuous return | max DD | Sharpe | MC 1y | holdout |
|---|---|---|---|---|---|---|
| DOGE | trend_follow | **+63.2%** | 11.3% | 1.10 | 67% | 2/3 pos, +28% alpha |
| DOGE | adaptive | +59.8% | 13.8% | 1.03 | 68% | 2/3 pos, +26% alpha |
| DOGE | mean_reversion | +54.4% | 12.9% | 0.98 | 69% | 2/3 pos, +32% alpha |
| SOL | adaptive | +30.7% | 6.0% | 1.12 | 59% | 2/3 pos, +11% alpha |

Sharpe above 1. Drawdown in the teens. Monte Carlo saying two-thirds odds of profit.
Positive alpha on 17 months of held-out data. **Every box ticked.**

And it was already honest about the failures — **BTC, ETH, and BNB were pulled outright:**
"no qualifying config across 700k configs/symbol." BTC and ETH simply never beat
buy-and-hold; `pass_alpha = 0` every round.

Two more results from this act worth keeping:

**Cross-engine parity check.** The kernel that selected the winners was validated against
the production engine: **final-balance gap = 0.00%**. The winners were not a GPU artifact —
the bug hunt came back clean. Whatever was wrong, it wasn't the code.

**Why losers lose** (same engine, same window, trade-level):

| config | return | win rate | max DD | Sharpe |
|---|---|---|---|---|
| SOL loser | −48% | 33% | **72%** | −0.01 |
| SOL winner | +8% | 29% | **5%** | 0.71 |
| DOGE loser | −48% | 26% | **81%** | 0.12 |
| DOGE winner | +46% | 27% | **13%** | 1.40 |

The counter-intuitive finding: **win rate is ~27% for winners and losers alike.** Win rate
is not the differentiator — drawdown control is. Losers pyramid into losing positions with
no stop-loss until a bad regime becomes an 81% hole.

---

## Act 4 — Walk-forward: the kill

**Source:** `saved_results/STRATEGY_REGISTRY.md` (2026-06-04)

The honest search still had one hole, and it's the subtle one that makes this story worth
telling. The holdout was reserved from *ranking* — but I ran the search **seven times** and
kept what survived. Selecting across rounds by holdout performance makes the holdout part
of the target. It had leaked. It just leaked slowly.

So: a **locked holdout** — 20% of the data, sealed before the search began, touched exactly
once, at the end. Plus a **deflated Sharpe ratio** (López de Prado — corrects Sharpe for the
number of configurations tried), a bootstrap test, and a 95% significance gate.
**8 symbols × 20,000 trials = 160,000 configs.**

Verbatim from the registry:

> **DEFINITIVELY CLOSED 2026-06-04:** re-ran via `cpu_param_search` with the new statistical
> gates (locked 20% holdout never searched + deflated Sharpe + bootstrap + 95% gate) across
> 8 symbols × 20k trials = 160k configs.
> **RESULT: 0/400 winners pass on ANY symbol.** Deflated Sharpe ≤ ~0 everywhere
> (best = BTC +0.10, worst = ADA −0.96) → best-of-20k config is indistinguishable from luck.
> **Locked-holdout returns −42% to −49% on DOGE/LINK/XRP.** This is the rigorous proof, not
> an assumption. **DO NOT re-run directional indicator sweeps.**

**DOGE: +63.2% in the search → −42% to −49% on data the search never saw.**

Deflated Sharpe ≈ 0 is the technical heart of it. It says: given that you tried 20,000
configurations, a Sharpe of 1.10 is *exactly what you'd expect from the best of 20,000 coin
flips*. The number wasn't wrong. It just didn't mean anything.

**Corroboration from three independent angles:**

*Shorting, 10 rounds* (`shorting_majors_2026-06-03/CONSISTENCY_RESULT.txt`) — the cleanest
single artifact in the whole archive:

```
========== ETHUSDT (10 rounds) ==========
 configs clearing gate in >=1 round (any +alpha): 5   [luck-inflated]
 BEST holdout alpha across all rounds:            +1.70%
 configs with MEANINGFUL alpha (>3.0%):           0
 configs recurring in >=2 rounds:                 0
 configs BOTH meaningful AND recurring:           0  <-- the only real-edge signal
```

Five configs "cleared the gate" on ETH. Zero cleared it twice. Zero cleared it meaningfully.
The gate was measuring luck, and the recurrence test proves it.

*Multi-timeframe* (`mtf_2026-05-30/ROBUSTNESS_GRID.txt`) — BTC, ETH, BNB and XRP show
**zero survivors at 15m, 1h, and 4h**. Not a timeframe problem. A no-edge problem.

*Rolling 5-fold walk-forward on regime filters* (`regime_majors_2026-06-03/`) — ETH's
headline **+128%** decomposed into one lucky in-sample fold; honest rolling WF gave
**avg testRet −5.4%**, profitable in 2/5 folds. The verdict on record:

> ETH: 3/5 beat, only 2/5 profitable, avg testRet −5.4%. **FAILS rigor. The +128% was one
> lucky in-sample fold.**

---

## Act 5 — What actually survived

The program didn't end at zero. Five independent lines of attack all converged on the same
answer, and it isn't the answer anyone wants.

**TIER 0 — DISPROVEN** (from `STRATEGY_REGISTRY.md`):
- Directional indicator timing (EMA/MACD/RSI/Bollinger/Ichimoku), long-only and long+short
- Funding carry as a yield product (~0-to-negative net, below T-bills)
- Leverage ("multiplies edge, doesn't create it" — financing 4–11% exceeds any edge found)
- Cross-sectional momentum (marginally above chance: 15 survivors vs 13.5 expected)
- Month-scale direction regimes (flip ~70%/month — not tradeable)
- Time-of-day (one real signal at 13h UTC, worth ~3bps — below costs)

**What survived:**
- **The Drawdown Shield** — hold above a slow MA, cash below, size by volatility target.
 Cuts drawdown on **18/18 coins, 86/90 folds**; median max DD **67% → 39%**. It does *not*
 improve Sharpe. It makes holding survivable. That's the honest claim.
- **The funding fade** — fade crowded BTC/ETH perp funding. t = 3.36, net Sharpe ~1.15.
 Small, majors-only, needs pooling. The only fee-clearing directional edge in the archive.

The through-line, from the 2026-07-15 research report:

> **The only thing that survived honest testing is risk management, not signal.**

And the re-tuning experiment (`retune_walkforward.rs`) — the "just constantly re-tune the
bot to the market" hypothesis, tested directly, 48 monthly steps:

| | re-tuned | buy & hold |
|---|---|---|
| BTC | +31.8% | **+49.2%** (BTC rose → re-tuning lags) |
| ETH | **+18.1%** | −42.1% (ETH fell → re-tuning wins) |
| SOL | **+63.9%** | −36.3% |
| DOGE | **+57.4%** | −36.7% |

Positive months: **17–23 out of 48 — below 50% on every asset.** Re-tuning works, but only
as crash avoidance. It wins when the asset *falls* and lags when it *rises*. Defensive, not
offensive. Same answer, fifth time.

---

## The numbers, for the thumbnail

| | |
|---|---|
| Configs tested, 1h GPU sweep | **3,500,000** (500k × 7 symbols) |
| GPU threads launched | **21,000,000** (3M × 7) |
| Throughput | **761 configs/sec** on a GTX 1060 |
| Best BTC config out of 500,000 | **+0.10% in-sample / +0.07% OOS** |
| Configs in the final honest search | **700,000 per symbol** |
| Winners passing the locked holdout | **0 of 400** |
| Deflated Sharpe, best symbol | **+0.10** (BTC) — indistinguishable from luck |
| DOGE, search → locked holdout | **+63.2% → −42%** |
| Shipped catalog scored honestly | **12 of 12 FRAGILE** |
| Symbols with zero survivors at any timeframe | **BTC, ETH, BNB, XRP** |
| Independent confirmations of "no directional alpha" | **5** |

---

## The three lessons (the actual video)

**1. A holdout you look at more than once is not a holdout.** The honest search reserved 17
months from ranking and *still* leaked, because running 7 rounds and keeping the survivors
selects on the holdout. Only a locked holdout — sealed before the search, opened once —
told the truth. The gap between those two protocols is the gap between +63% and −42%.

**2. Deflated Sharpe is the whole ballgame when you search at scale.** A Sharpe of 1.10 is
impressive from one strategy and meaningless as the best of 20,000. The GPU didn't help me
find an edge — it helped me manufacture 3.5 million chances to fool myself. **The faster
your search, the more rigorously you must discount what it finds.** That is the actual
lesson of GPU backtesting, and it's the opposite of the pitch.

**3. The negative result is the product.** Every honest test pointed the same direction:
no directional alpha, but real, reproducible risk management. Drawdown reduction on 18/18
coins survived everything the search couldn't. The thing that works is boring, and it was
found by the same machinery that disproved everything exciting.

---

## Reproducing / where everything lives

⚠️ **`saved_results/` and `past_data/` are gitignored** (`.gitignore` lines 26 and 23).
245 MB / 425 files of research output, and 2.2 GB of market data, exist **on this machine's
disk only** — not in git, not in any database, no backup. `git clean -xfd` destroys all of
it. This document lives outside that directory deliberately.

| What | Where |
|---|---|
| 5m randomness (3 RNG seeds) | `saved_results/mtf_2026-05-30/5m_s{0,1,2}/` |
| Multi-timeframe grid + verdict | `saved_results/mtf_2026-05-30/ROBUSTNESS_GRID.txt` |
| The 500k GPU sweep + log | `saved_results/gpu_sweep_500k/sweep.log` |
| Honest search (700k/symbol) | `saved_results/honest_search_2026-05-29/SUMMARY.md` |
| Catalog scored FRAGILE | `saved_results/robustness_baseline/results.csv` |
| Shorting: 0 recurring survivors | `saved_results/shorting_majors_2026-06-03/CONSISTENCY_RESULT.txt` |
| Rolling 5-fold WF, fold tables | `saved_results/regime_majors_2026-06-03/ROLLING_WALKFORWARD.txt` |
| **The final verdict + Tier 0/1** | `saved_results/STRATEGY_REGISTRY.md` |
| Drawdown Shield validation | `saved_results/RESEARCH_2026-07-15_momentum_significance_drawdown_shield.md` |
| Tracked findings (in git) | `STRATEGY_RESEARCH_FINDINGS.md` |

**Code:** CUDA kernels in `kernels/walk_forward_backtest.cu` and `kernels/monte_carlo.cu`;
drivers in `src/bin/{gpu,cpu}_param_search.rs`; the Rust reference port in
`src/walk_forward_kernel.rs`; statistics in `src/validation_stats.rs` (deflated Sharpe,
bootstrap). GPU is opt-in — `cargo build --release --features gpu --bin gpu_param_search`.

One caveat worth stating on camera: `ml_test` writes **only to stdout**. Every finding from
it — the permutation tests, the 86/90 folds — survives only as prose hand-transcribed into
these markdown files. The raw numbers are gone unless re-run.



# Part II — Strategy Research Findings

> **Snapshot note (2026-07-16):** this is an older copy of the tracked
> `EpochalQuant_Bot/STRATEGY_RESEARCH_FINDINGS.md`. The canonical file has since gained a
> **§6 follow-up** (basis/macro, regime conditioning, the multi-sleeve book) — reproduced
> below — and a **§7 newer-strategy audit** (grid/Donchian/options/MM/Polymarket) that is
> summarized in **Part V**. Where numbers overlap, the tracked file wins.

_Last updated: 2026-06-27. Scope: the strategy/regime/allocation work done in response to the "how to fix the indicators" and "better regime filter" advice. Everything here is reproducible with the `ml_test` modes listed at the bottom._

---

## 0. TL;DR — what we tested and what's true

| # | Thing we tested | Verdict | Status |
|---|---|---|---|
| 1 | **Funding fade** (fade crowded BTC/ETH funding) | ✅ **Real, validated edge** (t=3.36, net Sharpe ~1.15) | **LIVE-WIRED** + now a catalog preset. Live orders need an operator flag |
| 2 | **Regime throttle** on the Drawdown-Shield (vol-blowoff + trend-slope cut) | ❌ **Timing drag** — doesn't beat the plain shield | Tested, **not shipped**. Harness kept as tooling |
| 3 | **Order-Flow Imbalance (OFI)** as a directional signal | ⚠️ **Real + orthogonal, but SUB-COST** — can't pay fees as a standalone trade | Vetted **feature**, not a tradeable sleeve |
| 3b | **OFI as a _divergence filter_ on the funding fade** | ❌ **REJECTED 2026-08-08** — the t=2.75 came from fold-boundary sampling, not an edge; traded continuously it adds nothing and it is flat-to-negative on untouched Apr–Jul 2026 data | **REMOVED** from the bot, form, preset and chat bots (§2.3b) |
| 4 | **Bandit allocator** (let P&L allocate capital, don't classify the regime) | ⚠️ **Works as designed, but premature** — can't beat equal-weight robustly yet | Validated **infrastructure**, not live |

**One-sentence summary:** after the 2026-08-08 audit there is **no validated new edge** — the OFI divergence filter was withdrawn (§2.3b), and the funding fade itself is now only *unrefuted*, not confirmed, pending a `--fpool` re-audit under an execution-faithful protocol.

---

## 1. The mental model that kept being confirmed

Across every experiment, the same five principles held. These are not opinions — each was *measured* here.

1. **Indicators are filters, not signals.** Price-derived indicators (RSI/MA/Bollinger/etc.) have no durable standalone edge (proven earlier across 160k configs; re-confirmed: even the OFI signal that *is* real can't be traded directly). The value of an indicator is gating *when* a real signal is allowed to act, not generating the signal.
2. **The edge lives in the risk/portfolio layer, not the entry.** The funding fade is the proof: the *same* signal loses money traded naively every 8h but makes money with a conviction gate + multi-day holds + pooling. Same signal, different risk wrapper, opposite outcome.
3. **Orthogonal information is the real lever.** The two genuine edges we've found (funding, and the OFI *feature*) are both **non-price**. Stacking more price indicators adds nothing; adding an independent information source adds something — *if* it clears costs.
4. **Equal-weight is a brutally hard baseline.** A static "run all your strategies at equal weight, never switch off" ensemble beat our adaptive bandit out-of-sample. Cleverness has to *earn* its complexity against this bar, and usually doesn't.
5. **Validate before shipping — and be willing to get a "no".** Two of the four things here got a negative/premature verdict. Not shipping them is the win: each would have bled fees or added risk in production for no gain.

---

## 2. The four findings in detail

### 2.1 Funding fade — the one real, deployable edge ✅

**What it is.** Crypto perpetual funding flips sign depending on which side (longs/shorts) is crowded. When funding gets extreme, that crowded positioning tends to partially revert. The strategy fades it: **short when longs are over-crowded, long when shorts are**, on **BTC and ETH only**, holding ~24h.

**Why it works where naive versions don't.** Trading it every 8h loses to fees. It only clears costs with three things together:
- **Conviction gate** — only trade the top ~50% of `|funding_z|` (the most extreme crowding).
- **Multi-day / 24h holds** — the reversion plays out over days, not hours.
- **Pooling BTC + ETH** — tightens significance from borderline to robust.

**The numbers (walk-forward, net of 10bps taker round-trip):** pooled BTC+ETH, top-50% gate, 1-day hold → **t = 3.36**, net **+0.19%/trade**, annualized **net Sharpe ~1.15**. Positive in 4 of 5 calendar years.

**Honest caveats:** it roughly *matches* buy-and-hold over a bull window at better risk-adjustment — it is **not** a market-beater; its value is being **direction-agnostic** (makes money up or down). It lost in the 2025 grind-down (a trend regime with no liquidation reversal). Majors only — the signal is noise on smaller alts.

**Status:** **LIVE-WIRED** — it has been a real `funding_fade` bot type (engine handler + frontend create-bot form + triple safety gate) since June. This session it was also added as a **one-click strategy-library preset** ("Funding Fade (BTC + ETH)") so users can discover it, not just hand-build it. **Live order placement still requires the operator to set `FUNDING_FADE_LIVE_ENABLED=true` on the server**; until then a "live" funding-fade bot runs as paper.

---

### 2.2 Regime throttle on the Drawdown-Shield — timing drag ❌

**Context.** The Drawdown-Shield is a validated capital-preservation overlay: hold the asset above its slow trend MA, go to cash below it, size by volatility target. It cuts max drawdown ~28 points across coins. The advice suggested adding continuous regime throttles (ADX / ATR / vol-percentile) on top.

**What we tested.** Layered a continuous throttle on the shield: step fully to cash when realized vol is in a **blow-off regime** (top decile of its own trailing history) **or** the trend MA isn't rising (a close-only trend-strength proxy, the spirit of an ADX floor). Fixed params, no tuning, walk-forwarded across 18 coins.

**Result vs the plain shield:**

| | plain shield | + throttle |
|---|---|---|
| mean max drawdown | 46% | 45% (cut on only **7/18** coins) |
| mean CAGR | +5% | **+0%** |
| mean Sharpe | 0.27 | **0.10** |

**Verdict: ❌ net timing drag.** It marginally helped drawdown on a fold basis but gutted return and Sharpe. **Root cause:** the shield's **vol-targeting already _is_ the continuous volatility throttle** (exposure ∝ 1/volatility). Bolting a hard vol-percentile cut on top is **redundant** and just costs return — the textbook "don't stack redundant indicators" mistake, now measured.

**Status:** the throttle is **not shipped**. The walk-forward harness was extended to A/B test throttle ideas (kept as tooling); the throttle itself stays off.

---

### 2.3 Order-Flow Imbalance (OFI) — real, orthogonal, but sub-cost ⚠️

**What it is.** Binance kline data carries `taker_buy_base_volume` — i.e. how much of each bar's volume was *aggressive buying* (lifting the offer) vs *aggressive selling* (hitting the bid). The imbalance `2·taker_buy/total − 1 ∈ [−1, 1]` is genuine microstructure — and it's already on disk for every symbol, **no new data source needed**. (A bug nearly hid it: the CSVs switch from millisecond to **microsecond** timestamps in 2025–2026 files; the loader was silently dropping the recent era until we normalized units.)

**Step 1 — does it predict? (Information Coefficient + permutation test).** Yes, strongly:

| feature | mean IC | p-value | sign-stability |
|---|---|---|---|
| **ofi_cum** | −0.059 | 0.002 | 88% |
| **ofi** | −0.055 | 0.002 | 88% |
| funding_z (for comparison) | −0.044 | 0.008 | 75% |

OFI has a **larger and more stable** information coefficient than funding, on BTC and ETH. The sign is **contrarian** (heavy aggressive-buying → lower forward returns: the aggressive takers get run over).

**Step 2 — can you trade it? (cost-aware holding sweep).** This is where it falls down.
- A subtlety we had to fix: `ofi_cum` isn't mean-zero (taker-buy ratio sits above 50% in an up-market), so naively fading it is structurally **short-biased** and loses to the drift. The fair test uses the mean-zero **`ofi_z`** (like funding_z is).
- With `ofi_z`, the fade is **genuinely significant at 1–3h horizons** (e.g. 3h top-50% gate: **t = +2.61**) — the edge is real.
- **But it's sub-cost:** the best real per-trade edge (~+0.03%) is **smaller than even the maker fee (0.04%)**, let alone taker (0.10%). Where it's significant (1–3h) it can't pay fees; where it might pay fees (≥12h) the significance collapses.

**Step 3 — is it just a funding proxy? (combine-gain).** No — it's genuinely **independent information**: signal correlation with funding ≈ **−0.01**, and combining the two lifts the IC slightly (+0.0065). Orthogonal, but too small to monetize, and an "only trade when both agree" gate doesn't rescue it.

**Verdict: ⚠️ a real, orthogonal microstructure edge that a fee-paying taker cannot capture** — the classic fate of order-flow signals. You'd need to be a **maker** (earning the spread instead of paying it), or use OFI as an **execution-timing / entry filter** layered on another strategy, not as a standalone signal.

**Status:** vetted **feature**, not tradeable on its own. It does **not** work as a filter on funding either — see §2.3b (rejected 2026-08-08).

---

### 2.3b OFI as a divergence filter on the funding fade — REJECTED (withdrawn 2026-08-08) ❌

> **This section previously reported a validated edge (t=2.75, 6/6 folds) and the filter was wired
> into the live `funding_fade` bot. An independent re-audit on 2026-08-08 — recomputed from the raw
> CSVs, with no reliance on the prior binaries or conclusions — found the result was an artifact of
> the research harness. The filter has been REMOVED from the bot, the create-bot form, the strategy
> library preset, and both chat bots. The original claim is preserved below as a post-mortem.**

**What was claimed.** OFI can't be traded directly (§2.3), but it is independent of funding, so the
hope was that it could filter the fade: take the trade only when live order flow is turning *against*
the crowded funding side (`sign(ofi_z) != sign(funding_z)`), and skip the "fade into momentum" entries.
The reported result at a 2-day hold on 1h bars was **+0.63%/trade, t=+2.75, 6/6 folds**, plus a
per-year table showing the 2025 loss cut from −74% to −9%.

**Why it was wrong — the harness, not the market.** `run_ofilter` never simulated trading. Inside each
of 8 chronological folds it advanced `i += hold` from the fold's boundary, sampling **one bar per
holding period starting at an arbitrary offset**. Re-running the identical protocol across every
possible offset shows the reported cell was a high-percentile draw from a lottery:

| protocol | archived offset | median offset | max | offsets reaching t≥2 | archived percentile |
|---|---:|---:|---:|---:|---:|
| 1h bars / 48h hold | **t=+2.57** | t=+0.78 | +4.06 | 10 of 48 | **90th** |
| 5m bars / 288-bar hold | **t=+2.51** | t=+0.66 | +3.00 | 34 of 288 | **96th** |

(The audit's own reimplementation reproduces the archived number to within 0.2 t — the +2.57 above vs
the +2.75 on record — and matches `--ofilter-locked` exactly, so this is a protocol effect, not a
reimplementation difference.)

**Component ladder (pre-cutoff corpus, DISAGREE variant):**

| | 1h/48h | 5m/288 |
|---|---:|---:|
| 1. fold reset + per-fold threshold refit (as archived) | t=+2.57 | t=+2.51 |
| 2. fold reset, single fixed pre-cutoff threshold | t=+2.62 | t=+2.49 |
| 3. **continuous event-driven, same threshold** | **t=+1.83** | **t=+0.48** |

Per-fold threshold re-fitting contributes essentially nothing (rows 1→2). The damage is entirely the
sampling cadence plus the ~4× loss of sample size it causes.

**Four independent failures:**

1. **Traded continuously** (evaluate every completed bar while flat, hold, repeat) the edge collapses —
   see row 3 above.
2. **On untouched data** (2026-04-01 → 2026-07-31, never used for any fitting): 1h/24h **−0.0249%/trade,
   t=−0.14** (n=165); 1h/48h **+0.0636%, t=+0.19** (n=100); 5m/288 **−0.1609%, t=−1.00** (n=170).
   Honest caveat: this window is underpowered — it would need +0.35%/trade (24h) or +0.67% (48h) to
   reach t=2 — so it cannot *confirm* a small edge either. It simply provides no support.
3. **The filter never beat the unfiltered fade.** 1h/48h pre-cutoff: unfiltered +0.2801% (t=+2.13) vs
   filtered +0.2484% (t=+1.85). Holdout: unfiltered +0.217% vs filtered +0.064%. At 5m the filter makes
   2025 *worse* (−84.8% → −106.5%), reversing the headline "rescues 2025" claim. The entire premise was
   that the filter *adds* something.
4. **Venue mismatch.** The research computed OFI from `past_data/{SYM}/5m`, which is Binance **spot**
   (`download_past_data.py` → `data.binance.vision/data/spot`), while the live filter read **perp**
   klines from `fapi.binance.com`. The claim that live was "byte-identical to `--ofilter`" was false.
   Re-run on perp price + perp flow (pre-cutoff, 1h/48h): fold stability 6/6 → **4/6**, t 2.57 → **2.03**,
   and the filter's margin over the unfiltered fade disappears (+0.2958% vs +0.2854%).

**It also already failed its own bar.** Running the unmodified `ml_test --ofilter --timeframe 1h` today,
with the four extra months now on disk, reports the 2d disagree row at **t=+1.25, 5/7 folds** — below the
`|t|≥2 AND ≥75% sign-stable` gate the tool prints beneath its own table. No reinterpretation needed.

**A second defect this exposed.** The archived headline is the **2-day** hold, but the shipped bot
defaults to `DEFAULT_HOLD_HOURS = 24`. At the 24h hold the archived protocol itself only reaches
t=+1.09 — the deployed configuration never cleared the bar even under the flattering harness. And
contrary to the "default off" note in the old text, both creation paths (`strategy_library.rs` preset
and the create-bot form) defaulted the checkbox **ON**.

**What survives.** OFI remains a vetted *feature* (§2.3) — it is simply not a filter that improves the
fade. The unfiltered funding fade at a 2-day hold is the one thing left with a pulse (pre-cutoff
+0.28%/trade t=+2.11; holdout +0.217% t=+0.66, n=101), but its pre-cutoff 95% block-bootstrap CI is
**[−0.008%, +0.570%]** — it is *not disproven*, which is not the same as validated. Paper data, not
capital.

**Process change adopted:** every candidate must be re-run across **all** sampling offsets before it is
believed. If it only survives at a handful of them, it is not real. This check costs seconds and would
have caught this before it reached a bot.

**Status: REJECTED — removed from the product 2026-08-08.** The `--ofilter` research tool is kept
deliberately, so this rejection stays reproducible.

---

### 2.4 Bandit capital allocator — sound infrastructure, premature ⚠️

**What it is (the "don't classify the regime" idea).** Instead of predicting the market regime and switching strategies, run several strategies at once and let **realized P&L** allocate the capital. We built this as a pure, tested module with three policies:
- **Equal-weight** (the baseline: "ensemble, never switch off").
- **Softmax-over-Sharpe** — weight ∝ `exp(temperature · decayed_rolling_Sharpe)`.
- **Thompson sampling** — draw each strategy's expected reward from its posterior, allocate to the winners.

It has the two safeguards the advice (correctly) insisted on: **exponential decay** (recent performance counts more, so a strategy that stops working loses capital automatically) and a **minimum-allocation floor** (no strategy is ever starved to zero and then misses the regime turn — the "premature exploitation" guard). The risk layer (caps, sizing) sits *above* the allocator.

**How we validated it.** Reconstructed four genuinely different daily strategy streams on BTC — buy&hold, drawdown-shield, a mean-reversion range strategy, and the funding fade — and walk-forwarded each policy.

**Result:**

| policy | CAGR | maxDD | Sharpe | beats equal-weight (out-of-sample) |
|---|---|---|---|---|
| equal-weight | +15% | 26% | 0.74 | — (baseline) |
| **softmax** | +21% | 22% | **0.82** | only **3/5** folds |
| thompson | +1% | 41% | 0.19 | 1/5 (too noisy with few arms) |
| _shield alone (best single)_ | +33% | 29% | _0.98_ | — |
| _buy & hold_ | +34% | 48% | _0.85_ | — |

**Verdict: ⚠️ works exactly as designed, but it's premature.** Softmax correctly down-weights the losing strategies and beats equal-weight on the full sample — but only marginally out-of-sample (3/5 folds), and **no policy beats just statically running the single best strategy** (the shield, Sharpe 0.98) or buy-and-hold's raw return. With a basket of 2 good + 2 losing arms, the bandit's only real job is "avoid the losers," and if you already know which strategy is best, static selection wins.

**The condition for it to matter:** a bandit earns its keep only with **≥3 individually-positive strategies whose leadership genuinely rotates** by regime. We don't have that yet (only the shield and pooled-funding are validated-positive, on different instruments). OFI was the hoped-for third arm — and it didn't graduate (sub-cost, §2.3).

**Status:** validated **infrastructure** (`src/portfolio/bandit_allocator.rs`, 6 unit tests), ready to drive a live allocation worker the day the strategy roster justifies it. Not wired to live capital.

---

## 3. Where each thing stands

| Strategy / component | Real edge? | Clears fees? | Live? |
|---|---|---|---|
| Funding fade (BTC+ETH) | ✅ yes | ✅ yes (taker) | ✅ wired; needs operator flag to place real orders |
| Drawdown-Shield (MA gate + vol-target) | ✅ yes (drawdown reducer, not alpha) | ✅ robust at daily rebalance | engine gate exists; backtest-faithful; bot-only |
| Regime throttle on the shield | ❌ no (redundant) | — | not shipped |
| OFI — standalone directional fade | ✅ yes (as a feature) | ❌ no (sub-cost as a taker) | not tradeable on its own |
| OFI — divergence filter on funding | ❌ no (t=2.75 was a sampling artifact) | ❌ does not beat the unfiltered fade | **REJECTED 2026-08-08**, removed from the product |
| Bandit allocator | ⚠️ as-designed | — | infrastructure only |

---

## 4. Open questions / honest next steps

1. **Re-audit the funding fade itself (`--fpool`, t≈3.36) under an execution-faithful protocol.** It is the one remaining claimed edge, and it was validated by the same family of harness that produced the withdrawn OFI result (§2.3b). Until that is done, treat the fade as unconfirmed. Same for the `--fstack` persistence filter, which still ships defaulted ON.
2. **A genuine third positive sleeve** is the gate for the bandit going live. The OFI-filtered fade was the leading candidate and is now rejected; the cash-and-carry funding-yield (market-neutral) is what remains.
3. **Open-interest / liquidation data** is being collected live (multi-month wait, no free historical source) — still the outstanding hope for the 2025 failure mode, now that the OFI divergence filter has been withdrawn.
4. **Maker-side execution** would also change the standalone-OFI verdict — a 3bp edge matters a lot if you earn the spread instead of paying it. Untested.

---

## 5. Reproduce it yourself (tooling added/extended this round)

All in the research harness `src/bin/ml_test.rs` (run from `EpochalQuant_Bot/`):

| Command | What it does |
|---|---|
| `ml_test BTCUSDT --timeframe 1h --horizon 12 --ic --permtest` | Information-coefficient screen with permutation test. Now includes the `ofi`/`ofi_z`/`ofi_cum` and funding columns. The "does this predict at all?" gate. |
| `ml_test --osweep --timeframe 1h` | **NEW.** OFI cost-aware holding × conviction sweep (both `ofi_cum` and mean-zero `ofi_z` forms) + combine-gain-vs-funding test. The "can you actually trade it net of fees?" gate. |
| `ml_test --ofilter --timeframe 1h` | OFI-as-a-filter on the funding fade. **Kept only to keep the §2.3b rejection reproducible — its fold-boundary sampling is exactly the defect that manufactured the false positive. Do not use it to validate anything.** |
| `ml_test --ddwf` | Drawdown-Shield walk-forward vs buy&hold across the universe. Now also reports the **regime-throttle** A/B comparison. |
| `ml_test --bandit --timeframe 1h` | **NEW.** Reconstructs a multi-strategy basket on one instrument and walk-forwards each allocation policy (equal-weight / softmax / Thompson) vs the single best arm and buy&hold. |
| `ml_test --fsweep` / `--fpool` / `--fequity` | The original funding-fade vetting (holding sweep / pooled significance / equity curve). |

Code added this round:
- `src/portfolio/bandit_allocator.rs` — pure allocation policies (softmax-Sharpe, Thompson-Gaussian, decay, water-filling floor), 6 unit tests.
- `src/research/ic.rs` — OFI loader + causal aligner (`load_taker_flow_csv`, `align_taker_flow`) with ms/µs timestamp normalization.
- `src/strategy_library.rs` — `funding_fade_majors` catalog preset (+ frontend `apply_strategy_template` support for the `funding_fade` bot type).

---

_Discipline note: of the four things investigated this round, one was already a real edge (funding), one was redundant (throttle), one was real-but-sub-cost (OFI), and one was sound-but-premature (bandit). Three "no/not-yet" verdicts out of four is the system working — each avoided ship would have cost money or added risk in production for no gain._

---

## 6. Follow-up research (2026-06-28)

### 6.1 New data sources — basis (redundant), macro (no lead-lag)
- **Spot–perp basis** (`ml_test --ic` now screens `basis`/`basis_z`/`basis_mom`): survives on BTC but *weaker* than funding/OFI, noise on SOL where funding is also noise — a redundant, noisier funding proxy (basis *is* what funding is derived from). Not new alpha.
- **Cross-market macro** (`--ic --timeframe 1d`; FRED S&P/Nasdaq/VIX/DXY/10Y/2Y in `past_data/macro/`): **no significant next-day predictive edge** (all p>0.05). A suggestive contrarian-to-equities tilt, but the stock–crypto link is *contemporaneous* (both risk assets), not a tradeable lead-lag. Underpowered at daily frequency.

### 6.2 Regime conditioning of the funding fade (`--fregime`) — suggestive, not deployable
Does the fade's edge depend on the BTC-dominance / ETH-BTC regime? Bucketing fade trades into terciles of ETH/BTC momentum and a BTC-vs-alt-basket dominance proxy: the fade does **better when ETH/BTC is falling** (risk-off / BTC dominance rising — 2d `low` bucket +0.39%/trade) and worse when rising, **monotone at both horizons** — intuitive (crowded positions unwind in risk-off). But **no bucket clears |t|≥2 or the sign-stability bar** (best t≈1.5), the tercile split is underpowered, and it's **dominated by the OFI divergence filter** (t=2.75) we already have. Not worth a regime gate.

### 6.3 The honest multi-sleeve book (`--book`) — diversification is real; equal-weight wins
Allocate one pool across the three validated strategies — **fade + carry + shield** (BTC+ETH daily):

| | fade | carry | shield | **equal-weight book** |
|---|---|---|---|---|
| Sharpe | 0.24* | 13.85† | 0.85 | **0.96** |
| maxDD | 53% | 1%† | 32% | **22%** |

- **The sleeves are genuinely uncorrelated** (all pairwise \|corr\| ≤ 0.10), and the **equal-weight book is smoother** (Sharpe ~1, DD 22%) than any directional sleeve alone — the "diversify + risk layer" thesis delivering a real, sellable product.
- **The bandit allocator still does NOT beat equal-weight**, even with three *real* uncorrelated sleeves (softmax tilts into carry for lower DD but doesn't robustly beat equal-weight OOS; Thompson over-explores). **Verdict: ship equal-weight allocation; the bandit stays shelved.**
- \*The daily fade proxy here is weak (Sharpe 0.24) vs the real hourly+OFI-filter fade (~1) — so the real book is if anything *better* than shown. †Carry's Sharpe/DD are **inflated** (gross of basis mark-to-market risk) — any Sharpe-chaser over-weights it, so **cap carry's weight**.
- **Honest pitch:** an equal-weight, carry-capped fade+carry+shield book = smoother, uncorrelated crypto exposure (Sharpe ~1, DD ~22% vs BTC-hold's ~75%) — **not a market-beater** (BTC-hold +34% CAGR vs book +14%), but the most sellable *honest* product.

### 6.4 New tooling
`ml_test --osweep --ofilter --bandit --fregime --book` (+ basis/macro columns in `--ic`); `src/bin/l2_collector.rs` (order-book collector); `live_collector` heartbeat. Data: `past_data/macro/`.



# Part III — Strategy Registry + Drawdown-Shield Development Log

> **Two things live here:** (1) the **Strategy Registry** — the Tier-1 "survived" / Tier-0
> "disproven" ledger (2026-06-04); and (2) a **chronological development log** of the
> Drawdown-Shield / Balanced-Shield (2026-06-11), kept verbatim because it records *why* the
> shield had to be rebuilt three times to make the live bot reproduce the validated rule. For
> the shield's final validated numbers, Part IV §8 is the cleaner reference.

## Strategy Registry — what survived honest validation (2026-06-04)

The honest record of what we tested and what actually holds up. "Survives" =
passes rolling 5-fold walk-forward AND the multiple-testing guard (survivors >
~2× the count pure chance would produce), with realistic costs (>=25 bps/trade).

> **Shipped as the curated strategy library.** These survivors are now surfaced
> to users as regime-tagged choices via `src/strategy_library.rs` (single source
> of truth) → `GET /api/strategy-library` → the bot-creation picker
> (bot_form.rs) and the fund deploy dropdown (fund_manager.rs). Templates:
> `vol_gated_mean_reversion` (Choppy/high-vol), `trend_participation` (Bull),
> `regime_defensive` (Bear/all-weather), `balanced_growth` (bot-only, NOT
> fully guarded → not fund-deployable). The honest "nothing beats buy-and-hold
> in a sustained bull" caveat is baked into each template's copy. Directional
> indicator timing is deliberately NOT offered (Tier-0 disproven).

## TIER 1 — survived the guard (real, deployable with caveats)

### 1. Vol-gated mean-reversion ("Defensive")  ⭐ best downside product
- **Rule:** buy 1-day dips ONLY when trailing vol is above its trailing median
 (high-vol regime). Causal; sits in cash otherwise. Per-asset params vw∈{14,20,30}, k∈{0,0.5,1}.
- **Result:** 28 of 35 alts profitable in ≥4/5 unseen folds at 25 bps cost.
 Best: UNI +77%/fold, SUI +60, FET +49, AAVE/ETC/VET +41.
- **Character:** WINS in down/choppy markets (makes money while the asset falls
 −50 to −80%), LAGS in strong bull runs. It is a DOWNSIDE / drawdown-managed
 strategy, NOT an always-beats-hold strategy.
- **Honest claim:** "made money during the downturns where holding lost 50-80%."
 NOT "safe" (folds still −20 to −60%). NOT "beats buy-and-hold in bull markets."
- **Status:** passed 5-fold WF + multiple-testing guard. STILL OWED: a locked
 final-holdout the search never touched (use cpu_param_search --lock-holdout-frac).

### 2. Hybrid (trend-participation + vol-gated MR)  — growth-leaning variant
- **Rule:** hold while price > MA(50) (ride uptrends) OR buy-dip in high-vol regime.
- **Result:** captures bull upside the pure MR misses — sometimes beats BOTH pure
 strategies AND buy-and-hold (e.g. FET fold +778 vs B&H +541; UNI fold +110 vs +87).
- **Tradeoff:** gives up ~half the downside protection of pure MR (trend leg gets
 chopped in bears). A genuine middle-ground product.
- **Offer BOTH #1 and #2 as user-selectable** (per user decision): Defensive vs Balanced.
- **Status:** promising in spot-checks; NOT yet run through the full guarded search.

### 3. Holder trend-overlay (long-only, single asset)
- **Rule:** a holder who must keep an asset goes to cash when price < MA(N); else holds.
- **Result:** "LIKELY REAL EDGE" — 61 survivors vs ~26 chance; reduced drawdown on
 ~all alts, beat hold on both return & DD on 18/35.
- **Character:** pure risk-reduction overlay for treasuries that must hold a token.
- **Status:** passed the guard; same locked-holdout check owed.

## TIER 0 — DISPROVEN (do not revisit without a fundamentally new signal)
- Directional indicator timing (EMA/MACD/RSI/Bollinger/Ichimoku), long-only AND
 long+short: NO durable edge across 500k configs + multi-fold WF. (The pulled catalog.)
 ** DEFINITIVELY CLOSED 2026-06-04: re-ran via cpu_param_search with the new
 statistical gates (locked 20% holdout never searched + deflated Sharpe +
 bootstrap + 95% gate) across 8 symbols × 20k trials = 160k configs.
 RESULT: 0/400 winners pass on ANY symbol. Deflated Sharpe <= ~0 everywhere
 (best=BTC +0.10, worst=ADA -0.96) → best-of-20k config is indistinguishable
 from luck. Locked-holdout returns -42% to -49% on DOGE/LINK/XRP. This is the
 rigorous proof, not an assumption. DO NOT re-run directional indicator sweeps.**
- Funding carry: ~0-to-negative net now, below T-bills. Not a yield product.
- Leverage: multiplies edge, doesn't create it; financing (4-11%) exceeds any edge found.
- Cross-sectional momentum: real mechanism but only ~marginally above chance (15 vs 13.5).
- Month-scale DIRECTION regimes: flip ~70%/month, not tradeable. (Vol regimes ARE persistent → basis of #1.)
- Time-of-day: one real signal (13h UTC weak) but ~3bps, below costs.

## KEY METHODOLOGY (do not violate)
1. Rolling multi-fold walk-forward, blind train-select — NEVER single split.
2. Multiple-testing guard: compare #survivors to chance baseline. Many configs
  ALWAYS produce false winners; only a count >> chance is real.
3. Realistic costs (>=25 bps); recompute capital-honestly (not on notional).
4. Beat the RIGHT benchmark: vs buy-and-hold for directional; "positive" for
  market-neutral; vs T-bills for "yield".
5. "Beats B&H by losing less" is downside protection, NOT profit — label honestly.

## RE-TUNING TEST (2026-06-04) — "constantly tune the bot to fit the market"
Tested the hypothesis directly (src/bin/retune_walkforward.rs): every 30d,
optimize 3000 indicator configs on trailing 90d, trade next 30d with the best,
roll forward. Causal, 1h, 48 monthly steps.
RESULT (re-tuned compounded / buy-and-hold):
 BTC +31.8% / +49.2%  (BTC ROSE -> B&H wins, re-tune lags by 17pts)
 ETH +18.1% / -42.1%  (fell -> re-tune wins by avoiding crash)
 SOL +63.9% / -36.3%  (fell -> re-tune wins)
 DOGE +57.4% / -36.7% (fell -> re-tune wins)
 positive steps: 17-23 / 48 on every asset (BELOW 50%).
VERDICT: Re-tuning DOES fix the static config's catastrophic OOS collapse
(static best-of-20k did -41..-49% on next window; re-tuned is positive). So
adaptivity genuinely matters — a real correction. BUT it's DEFENSIVE, not
offensive: wins only when the asset FELL (crash avoidance), LAGS buy-and-hold
when the asset ROSE (BTC), right <50% of months. Indicators + re-tuning =
risk-managed/defensive strategy, NOT a beat-buy-and-hold offensive edge.
This is the SAME defensive profile found 3 independent ways now (vol-gated MR,
holder overlay, adaptive re-tune) -> strong evidence the defensive product is real,
and that offense (beat B&H in bull markets) is structurally unreachable here.

---

### ▸ Drawdown-Shield / Balanced-Shield development log (2026-06-11)

_The entries below are a chronological engineering log, kept verbatim. The arc: the overlay
was validated in research → the first live template did **not** reproduce it (the backtest
silently ignored the trend gate; a `trend_follow` bot trades above the MA instead of holding)
→ root-caused and rebuilt as a two-sided gate that makes live = the validated pure-hold rule
→ shipped fund-deployable → then a **Balanced Shield** (partial below-trend exposure) was
added to keep bull upside. **For the clean validated numbers, see Part IV §8.**_

## DRAWDOWN-SHIELD OVERLAY (2026-06-11) — trend filter + vol-target, the strongest DD reducer found
Searched long-only "scale exposure 0..1" overlays for ones that GREATLY cut max
drawdown OOS at little return cost. Harness: /tmp/dd_wf.py (+dd_analyze, dd_robust),
1h bars resampled from past_data, 35 symbols × 6 rolling contiguous folds = 210 OOS
obs per overlay, FIXED params (no per-fold tuning → no selection overfit), causal
(weight_t→return_{t+1}), net of fees.
RANKING (median over 210 obs, buy&hold = -24%/fold ret, 67% maxDD):
 ma400 × voltgt70   DD ratio 0.605 (67%→36%)  ret delta +15pts  ← winner
 ma200 × tsm40d     DD ratio 0.586            ret delta +18pts
 ma200 × voltgt70   DD ratio 0.620            ret delta +13pts
 (single overlays weaker: ma200 alone 0.789, tsm40d 0.724, voltgt alone ≥0.74)
THE COMBO (trend filter AND vol-target sizing) beats any single overlay — vol-target
on top of a trend gate is the real find.
WINNER ma400×voltgt70 — hold only above the 400h MA, position size = min(1, 0.70/realized_ann_vol):
 * cuts max drawdown on 100% of 35 assets (≥25% cut on 89%); DD ratio q25–q75 0.46–0.78.
 * HONEST cost (up vs down split): UP folds ret delta −32pts (DD still ×0.66);
   DOWN folds +29pts (DD ×0.60). Great DD reduction always; you pay in bull markets.
   Net return improves on this (bearish 2022–26) sample = crash avoidance, NOT alpha.
 * FEE/TURNOVER: hourly rebal over-trades (~170 RT/yr, dies at 25bps). DAILY rebal
   (~41 RT/yr) is robust: DD ratio 0.645 and ret delta +0.11 even at 25bps taker.
   => LIVE-PRACTICAL version = daily rebalance.
SAME defensive family as the rest (trend-gate + vol sizing). 4th independent
confirmation that the defensive/DD-managed product is the real edge.
LIVE-FAITHFULNESS GAP: vol_targeted sizing IS live; the simple price>MA gate is
BACKTEST-ONLY (research.rs BacktestRules.trend_filter_ma_bars). The live engine's
trend gate is the ADX-regime classifier (engine.rs non_trading_regimes), which is a
DIFFERENT (correlated) rule. To ship faithfully: either (a) promote trend_filter_ma_bars
to a LIVE gate + add a "Drawdown Shield" template (MA gate + vol_target 0.70 + daily
rebal), or (b) re-validate using the engine's actual regime classifier + vol_target.
Do NOT add to the deployable catalog as "validated" until the live engine runs the
exact validated rule.

## DRAWDOWN-SHIELD LIVE RE-VALIDATION (2026-06-11) — did NOT pass; template pulled
Built the live exit-to-cash gate (IndicatorConfig.trend_filter_ma_bars, enforced in
engine.rs: per-bot transition state, sells full base via execute_full_exit_for_bot
below SMA(n), suppresses buys, re-enters above) + a `drawdown_shield` template
(trend_follow + gate + vol-target). Re-validation via historical_console REVEALED
TWO blockers, so the template was NOT shipped (pulled from catalog; engine infra kept):
 1. CONFIG-CONVERSION GAP: historical_console parses HistoricalIndicatorConfig, whose
    → IndicatorConfig conversion HARDCODES trend_filter_ma_bars=None (research.rs ~3323).
    Proof: BTC backtest with gate off / 400 / 4800 bars → BYTE-IDENTICAL (43.5% ret,
    67% DD, Sharpe 0.421). The offline/backtest path silently ignores the gate.
 2. HOLD vs TREND_FOLLOW: the validated mechanism is HOLD + cash-below-MA + vol-target
    (pure overlay, ml_test --ddwf). The live template used strategy_mode=trend_follow,
    which TRADES above the MA instead of holding — so even with the gate applied it
    would not reproduce the overlay's DD cut. Live engine has no pure-hold mode.
 Also note: trend_filter_ma_bars=400 on 1h = ~17 DAYS, while the validated overlay used
 a 200-DAY MA — a units gap in my draft config too.
HONEST OUTCOME: validation did its job — caught that the live form doesn't deliver the
benefit. Did NOT flip fund-deployable; pulled the user-facing template (showing a
"Drawdown Shield" that doesn't shield = dishonest). TO SHIP FAITHFULLY: (a) carry
trend_filter_ma_bars through HistoricalIndicatorConfig + conversion (backtest parity),
(b) a pure-hold-above-MA execution (likely a new bot_type, not the indicator engine),
(c) re-validate that exact live bot reproduces ml_test --ddwf. Coordinate with the
parallel session that owns ml_test --ddwf.

## DRAWDOWN-SHIELD — FIXED + LIVE-FORM VALIDATED (2026-06-11, later)
Root-caused the failed re-validation and fixed it:
 * Two-sided LIVE gate (engine.rs `trend_gate_action` + process_signal_for_bot):
   a gate-enabled bot is driven ENTIRELY by the trend — Enter (buy full vol-target
   position) above SMA(n), Exit (sell to cash) below, Hold otherwise; the indicator
   strategy does NOT run. This makes live = the validated pure-hold overlay (not the
   trend_follow churn that failed). Unit-tested (trend_gate_tests).
 * Config-conversion gap CLOSED: HistoricalIndicatorConfig now carries
   trend_filter_ma_bars (from_model + to_model), so the backtest stops dropping it.
LIVE-FORM VALIDATION (/tmp/dd_live_form.py — the EXACT live rule: entry-only vol-target,
400h MA, hold-above/cash-below, net fees, 35 assets × 6 folds):
 median maxDD 67.0% → 39.4% (ratio 0.685); median ret −24.3% → −3.9%;
 DD reduced on 94% of assets (≥25% cut on 86%); per-fold DD reduced 91%.
 → the live two-sided gate REPRODUCES the validated DD reduction. (Slightly less than
 the continuous-rebalance 0.605 ratio — entry-only sizing — but strong.)
HONEST CAVEAT stands (parallel ml_test --ddwf): Sharpe does NOT improve on average; it's
a worst-pain/terminal-wealth win, lags a clean bull. Template copy says this plainly.
STATUS: drawdown_shield re-added to catalog as BOT-ONLY (fund_deployable=false).
REMAINING for fund-deployable: the offline backtest still runs the gate as a
strategy-overlay (not pure-hold), so a manager's backtest wouldn't match the live bot.
Make the backtest pure-hold when trend_filter_ma_bars is set, then flip deployable.

## DRAWDOWN-SHIELD — SHIPPED FUND-DEPLOYABLE (2026-06-11, final)
Closed the last gap: the OFFLINE BACKTEST now runs PURE-HOLD when trend_filter_ma_bars
is set (research.rs: when the gate is active, override the signal — enter one synthetic
vol-target BUY when flat above the MA, hold otherwise, cash below — so the indicator
strategy does NOT drive trades). This makes a fund manager's backtest run the IDENTICAL
rule as the live two-sided gate (engine.rs trend_gate_action).
BACKTEST RE-VALIDATION (historical_console, drawdown_shield config, 10 coins, full period):
 DD reduced on 10/10 coins; median maxDD ratio shield/hold = 0.42. e.g. BTC 67%→33%,
 ETH 77%→30%, SOL 95%→33%, ADA 85%→26%, AVAX 93%→20%. Returns mostly beat hold on the
 bearish sample; honest bull-lag visible (BTC +17% vs +46%, XRP −13% vs +60%).
ALL PREREQS MET → flipped drawdown_shield fund_deployable=true. The live gate, the
backtest, and the WF research all run the same hold-above/cash-below + vol-target rule;
DD reduction reproduced at every layer. Honest caveat (Sharpe does not improve; lags a
clean bull) is in the template's user-facing copy.

## RETURN-PRESERVING DD SEARCH (2026-06-11) — the DD/return frontier
Goal: keep ~market return AND cut drawdown. Harness /tmp/dd_wf2.py (1h, 35 assets ×
6 folds, scored on UPSIDE CAPTURE = overlay_ret/hold_ret in bull folds, net 10bps).
NO FREE LUNCH: more DD cut ⇒ more bull upside given up (clean monotone frontier).
 vt100 (vol-target only):  keeps 87% upside, DD ratio 0.97 (DD reduced 77% of cases)
 vt85:                     81% upside, 0.94
 ma400_k50 (50% inv below MA): 80% upside, DD ratio 0.84, DD cut on 93% ← best balance
 ma400_k33:               72% upside, 0.81
 vt50:                    60% upside, 0.74
 drawdown_shield (cash below MA): ~46% upside, 0.71 (max DD cut end)
TAKEAWAYS for "profit almost as much as market, lower DD":
 * ma400_k50 = partial de-risk (half-invested below trend, not all-cash): ~80% upside
   kept + 16% DD cut on 93% of coins. Implementable as a small extension of the live
   trend gate (a configurable below-MA exposure fraction instead of 0).
 * vt100 = pure vol-target hold: ~87% upside, mild-but-consistent DD cut. Needs a
   hold-execution (same as drawdown_shield needed the gate).
Neither is a free win; both are honest "keep most return, suffer less" middles between
buy&hold and the full Drawdown Shield.

## BALANCED SHIELD — BUILT + SHIPPED BOT-ONLY (2026-06-11)
The frontier search (48 cfgs × 35 pairs, daily/crossing rebalance, net fees) found the
sweet spot: 800h MA (~33d) + 50% below-trend exposure (NO vol-target). Keeps ~100% of
buy&hold's bull-market return AND cuts max drawdown ~18% on 97% of coins. Longer 800h MA
= far less whipsaw than the 400h Drawdown Shield, so full upside is retained.
BUILT:
 * IndicatorConfig.trend_below_exposure (k∈[0,1]; 0/None = full Drawdown Shield, 0.5 = Balanced).
 * execution.rs rebalance_to_target_weight_for_bot — spot, equity-based, 2% band, trades
   only the delta (restart-safe, low-turnover).
 * engine.rs gate: for k>0, rebalance to (above?1.0:k) on trend crossings; k<=0 keeps the
   binary Drawdown-Shield path (untouched/validated).
 * strategy_library: `balanced_shield` template (ma800,k0.5). Frontend apply carries the field.
 * Tests: balanced_shield_uses_partial_below_exposure + gate tests green.
LIVE RULE VALIDATED by the frontier WF (the weight = above?1:k rebalanced at crossings is
exactly what the live rebalancer does). BOT-ONLY (fund_deployable=false): backtest's
pure-hold override is full/cash only — teaching it fractional target weights (so a manager's
backtest matches the bot) is the remaining step before fund-deployable.
SPECTRUM now: Balanced Shield (keep ~all return, −18% DD) … Drawdown Shield (keep ~46%, −29% DD).



# Part IV — Research Report 2026-07-15
## Cross-Sectional Momentum, Permutation Significance, and the Drawdown Shield

**Scope:** one research session. Three tools built, three findings (two negative, one
positive). All numbers below are out-of-sample / walk-forward, net of fees, causal
(no look-ahead), and reproducible from the commands in §11.

---

## 1. Executive Summary

| # | Question asked | Answer | Status |
|---|---|---|---|
| 1 | Is there a cross-sectional momentum edge ("which coin outperforms?") | **No.** The apparent +15% was 1-week short-term continuation, not momentum. | ❌ Debunked |
| 2 | Can a permutation test give every signal a hard statistical floor? | **Yes.** `--permtest` built (circular-shift null). | ✅ Tooling |
| 3 | Does the Drawdown Shield survive walk-forward vs buy&hold? | **Yes.** Cuts drawdown on 18/18 coins, 86/90 folds. | ✅ **Validated** |

**The headline:** the only thing that survived honest testing is **risk management, not
signal**. The Drawdown Shield (cash below a slow MA + vol-target the held leg) reliably
cuts crypto's ~74% drawdown to ~46% out-of-sample. It does **not** beat buy&hold on
risk-adjusted return by Sharpe — it makes holding *survivable*. That is the product.

**The strategic conclusion:** this session is the 5th independent confirmation that
there is **no easy directional or cross-sectional alpha** in this universe that beats
buy&hold. Stop hunting signal. Ship risk management + the funding sleeve + honesty.

---

## 2. The Question

The session began from an external critique (ChatGPT) of the program's ML results,
which recommended: stop looking for better indicators, measure whether *any* signal
exists, use permutation tests, prefer stability over performance, and — the headline
suggestion — switch from **time-series** prediction ("will BTC go up?", a coin flip)
to **cross-sectional** prediction ("which coin outperforms?", allegedly easier).

An audit of that advice against the existing harness found that **~80% was already
implemented**: IC screening (`--ic`), rolling multi-fold walk-forward, simple-models-
first, fold-stability over peak performance, feature-importance-by-IC. The genuinely
new items were only two:

1. **Cross-sectional ranking** (never tested — all prior work was single-asset).
2. **Permutation testing** (no hard significance floor existed).

Those two became the session's work, plus a third that emerged from their results.

---

## 3. Prior Program Context (what was already known)

| Prior finding | Verdict |
|---|---|
| Direction prediction (ML) | Coin flip. No edge. |
| Price indicators (RSI/MACD/etc.) | No out-of-sample edge; catalog pulled after rolling WF. |
| Volatility forecasting | **Learnable** (R²≈0.3) — useful for *sizing*, not direction. |
| Trend filter (slow MA gate) | A **drawdown tool**, not alpha. |
| Funding z-score (fade crowding) | The one real signal. Small, majors-only, needs pooling. |

The pattern was already clear before this session. This session tested the two
remaining unexplored axes and confirmed the pattern again.

---

## 4. Methodology

Every result below obeys the program's existing discipline:

- **Causal only.** Signals use data up to bar *t*; returns are *t → t+1*. No look-ahead.
- **Rolling walk-forward**, not a single holdout. A strategy must win in a *majority of
 folds*, not overall — one lucky regime is noise.
- **Net of fees.** 10bps round-trip charged on turnover.
- **Fixed parameters.** No per-fold tuning, no parameter search — nothing to overfit.
- **Benchmarked against buy&hold**, the benchmark that actually matters in crypto.
- **Negative results are published**, not buried.

---

## 5. Tools Built

All three live in the CLI research harness `src/bin/ml_test.rs`. **These are terminal
instruments for the quant — they are NOT product features and deliberately have no UI**
(see §10). Run `ml_test --help` for the full mode list (added this session).

### 5.1 `--permtest` — permutation significance floor
Extends the `--ic` screen. Answers: *could pure noise have produced this Information
Coefficient?*

**Key design decision:** uses a **circular-shift null** (rotate the target in time),
**not** the i.i.d. shuffle that was recommended. Rationale: the IC target is an
*overlapping* forward return, so adjacent targets are heavily autocorrelated. A plain
shuffle destroys that serial structure, shrinks the null distribution, and makes almost
any feature look "significant" — the exact false positive the test exists to catch.
Circular rotation preserves autocorrelation *exactly* while breaking feature alignment.

Reports `null_p95` (the noise ceiling) and a two-sided `p_value` with the Phipson–Smyth
+1 correction (so a real signal never reports an impossible p=0). Deterministic per seed.
Implementation: `src/research/ic.rs::permutation_ic` + `PermIc`. **3 unit tests passing**
(noise → insignificant, perfect signal → significant, determinism).

### 5.2 `--xmom` — cross-sectional momentum ranker
Ranks an 18-coin universe weekly by trailing return; long winners / short losers.
Reports a long-only book (vs equal-weight hold, rolling WF) and a market-neutral
long-short sleeve (with beta/corr to BTC). Refined with skip-recent (12-1) momentum,
inverse-vol (risk-parity) leg weighting, a portfolio vol-target overlay, and a
**skip-decomposition diagnostic** that locates where the edge actually lives.

### 5.3 `--ddwf` — Drawdown-Shield walk-forward
The product test. A causal overlay on *holding* the asset:

```
exposure_d = [close_d > MA_d] · clamp(target_vol / realised_vol_d, 0, 1)
```

i.e. **go to cash below the slow MA** and **scale down when realised vol runs hot**
(never levering past 1×). Daily rebalance, net of turnover. Walk-forwarded fold-by-fold
against plain buy&hold across the universe, with a bull/bear honest-cost split.

---

## 6. Finding 1 — Cross-Sectional Momentum: **Debunked**

### 6.1 The exciting first result (before refinement)

Raw momentum (4-week formation, weekly hold, equal-weight legs) looked like a find:

| Book (10% legs) | CAGR | Sharpe | maxDD | beta / corr to BTC |
|---|---|---|---|---|
| Long-short (winners − losers) | **+15%** | 0.52 | 58% | **+0.08 / +0.09** |
| Long-only top decile | +8% | 0.55 | 86% | — |
| Equal-weight basket (hold) | −8% | 0.20 | 69% | — |
| BTC-only (hold) | +14% | 0.52 | 64% | — |

A +15% market-neutral sleeve with beta≈0 is exactly the "uncorrelated alpha" the
critique pointed toward. It was tempting.

### 6.2 The refinement that killed it

Applying **skip-recent (12-1) momentum** — a standard robustness check that excludes the
most recent period from the ranking, so short-term reversal can't contaminate a
medium-term signal — collapsed the edge to −10%.

To disentangle that from the simultaneous weighting change, a **skip-decomposition** was
added (equal-weight 10% long-short, varying *only* the skip gap):

```
WHERE IS THE EDGE? equal-weight 10% long-short by skip-recent gap:
 skip=0 (incl. recent): CAGR  +15%   Sharpe +0.52   maxDD 58%   (217 rebalances)
 skip=7d:               CAGR  -10%   Sharpe -0.06   maxDD 50%   (216)
 skip=14d:              CAGR  -13%   Sharpe -0.11   maxDD 68%   (215)
 skip=21d:              CAGR  -28%   Sharpe -0.57   maxDD 80%   (214)
```

**This is conclusive.** The entire edge sits at `skip=0` and decays monotonically into
reversal. Robust momentum survives the skip; this does not.

### 6.3 What it actually was

Not momentum — **1-week short-term continuation** (last week's winners win for exactly
one more week). That is the most fragile, most fee-sensitive, fastest-arbitraged signal
class there is. And even at its best it is **not worth trading**:

- Its Sharpe (0.52) merely **matches BTC buy&hold** (0.48).
- It requires weekly turnover across 18 alts — far more fee/slippage exposure than
 holding BTC, for the same risk-adjusted return.
- It was never fold-validated for stability.

### 6.4 Post-refinement numbers (skip=7d, risk-parity weighted)

```
LONG-ONLY top fraction:
leg_frac   CAGR  Sharpe  maxDD | WF ret>hold  WF Shrp>hold | verdict
     10%   -34%    0.01    87% |     3/6          2/6      | no edge vs hold
     20%   -14%    0.12    72% |     3/6          3/6      | no edge vs hold
     33%   -15%    0.06    68% |     3/6          2/6      | no edge vs hold

MARKET-NEUTRAL long-short — RAW vs vol-target 15% (cap 2×):
leg_frac | rawCAGR rawShrp rawDD | vtCAGR vtShrp vtDD |  beta   corr
     10% |   -10%   -0.06    50% |   -9%   -0.39   43% | +0.04  +0.05
     20% |   -10%   -0.24    46% |   -6%   -0.22   30% | +0.01  +0.02
     33% |    -7%   -0.23    39% |   -5%   -0.16   35% | +0.01  +0.03
```

**Verdict: no robust cross-sectional momentum edge in this universe.** The one axis the
critique was most confident about turned out to be another dead end — but a *cleanly
diagnosed* one, which is the point.

---

## 7. Finding 2 — Vol-Target Overlay: **Validated as a risk tool**

Even on a losing signal, the portfolio vol-target overlay did its job (see the
raw→vt columns above):

| Leg | rawDD | vtDD | Effect |
|---|---|---|---|
| 10% | 50% | **43%** | −7 pts |
| 20% | 46% | **30%** | −16 pts |
| 33% | 39% | **35%** | −4 pts |

**It cannot rescue a negative-Sharpe signal** (vtShrp stays negative — vol-targeting a
loser just scales the losses). But it is **reusable risk infrastructure** on *any*
signal, and it became the basis for the Drawdown Shield. This confirms the program's
existing thesis and the critique's own point: **position sizing matters more than the
entry signal.**

---

## 8. Finding 3 — The Drawdown Shield: **VALIDATED** ⭐

The headline result. Config: **200-day trend MA**, **50% annualised vol target**, cap
1× (no leverage), daily rebalance, 10bps turnover, 5 walk-forward folds, 18 coins.

### 8.1 Per-coin results

```
coin       HOLD c/dd/sh        SHIELD c/dd/sh   | ΔDD pts  WF DD-cut  WF Sh>=h
BTC     +33%/ 48%/0.84      +38%/ 27%/1.10      |  -20.9     5/5        2/5
ETH      +8%/ 65%/0.45      +21%/ 33%/0.69      |  -32.4     5/5        3/5
SOL     +18%/ 80%/0.65      +25%/ 39%/0.74      |  -40.6     5/5        1/5
BNB     +25%/ 55%/0.68       +1%/ 54%/0.21      |   -0.7     3/5        1/5
XRP     +41%/ 66%/0.81       +6%/ 48%/0.34      |  -17.5     4/5        2/5
DOGE     +8%/ 81%/0.54       +7%/ 50%/0.37      |  -31.0     5/5        2/5
ADA     -18%/ 81%/0.21       -1%/ 51%/0.14      |  -30.3     5/5        3/5
AVAX    -24%/ 86%/0.16       +4%/ 40%/0.29      |  -45.9     5/5        3/5
LINK     +5%/ 73%/0.49       -4%/ 46%/0.07      |  -26.6     5/5        1/5
DOT     -39%/ 89%/-0.18      -9%/ 57%/-0.13     |  -32.3     5/5        2/5
LTC      -2%/ 63%/0.35      -10%/ 55%/-0.11     |   -7.7     5/5        2/5
TRX     +51%/ 43%/0.99      +43%/ 25%/1.02      |  -17.6     4/5        2/5
ATOM    -39%/ 90%/-0.19     -15%/ 55%/-0.39     |  -35.4     5/5        2/5
NEAR    -30%/ 89%/0.15       +5%/ 57%/0.30      |  -32.0     5/5        1/5
UNI     -18%/ 83%/0.28      -26%/ 69%/-0.48     |  -13.3     5/5        0/5
FIL     -42%/ 93%/-0.02      +1%/ 39%/0.17      |  -53.9     5/5        2/5
ETC     -26%/ 81%/0.05       -3%/ 47%/0.10      |  -34.1     5/5        1/5
XLM     +10%/ 74%/0.51      +14%/ 40%/0.51      |  -33.7     5/5        2/5
```

### 8.2 Aggregate

```
mean maxDD   hold 74%  ->  shield 46%    (-28 pts, DD cut on 18/18 coins)
mean CAGR    hold -2%  ->  shield +5%
mean Sharpe  hold 0.38 ->  shield 0.27
walk-forward: shield cut DD in 86/90 coin-folds, kept Sharpe>=hold in 32/90
```

### 8.3 The honest cost (bull lag vs bear save)

Each coin-fold split by the **sign of buy&hold's return** in that fold:

```
BULL folds [42]: shield return -28.6 pts/fold (the give-back),  maxDD 45% -> 27%
BEAR folds [48]: shield return +22.5 pts/fold (the save),       maxDD 62% -> 25%
```

This reproduces the original prototype's up/down result (~−32 / +29 pts) independently.

### 8.4 What this means

**The good:**
- **Drawdown reduction is robust and near-universal** — 18/18 coins, **86/90 folds
 (96%)**, averaging −28 points (74% → 46%). Validated out-of-sample, not curve-fit.
- **DD is cut in BOTH regimes** — bull folds 45%→27%, bear folds 62%→25%. It is not
 merely "sitting out bear markets."
- **On BTC it is strictly better**: +33%→**+38%** CAGR, 48%→**27%** DD, Sharpe
 0.84→**1.10**.
- On the broad alt basket it improves return too (−2%→+5%), because the trend gate
 exits the alt bear markets that destroyed buy&hold (AVAX −24%→+4%, NEAR −30%→+5%,
 FIL −42%→+1%).

**The honest caveats (not tuned away):**
- **Mean Sharpe DROPS** (0.38→0.27); only **32/90 folds** keep Sharpe ≥ hold. Cause:
 the shield spends days flat in cash, which deflates the Sharpe ratio even as it lifts
 CAGR and cuts DD. On choppy alts the trend gate whipsaws (LINK 0.49→0.07, UNI
 0.28→−0.48, LTC 0.35→−0.11 — DD falls but Sharpe worsens). So it is **not** cleanly
 "better risk-adjusted" by Sharpe. It is better **terminal wealth + far better
 worst-case pain** — what a real holder feels, and what Sharpe under-credits.
- **The CAGR gain is partly an artifact** of an alt-heavy universe in a bleed period.
 The bull-fold give-back (−28.6 pts) is the true cost in a rally. Do **not** market
 this as a return improvement.
- **Survivorship:** these are 18 coins that exist *today*.
- Parameters (200d / 50% / cap 1×) are reasonable defaults, **not** optimized.

**Verdict: this is the shippable, honest product.** "Hold crypto without the −75%."

---

## 9. Strategic Conclusion

Five independent lines of research now agree: **there is no easy directional or
cross-sectional alpha in this universe that beats buy&hold risk-adjusted.** That is not
a failure — it is the rare honest finding most retail quant tools never reach, and it
should now *drive product strategy* rather than be re-litigated.

The realistic product is three pillars:

1. **Risk-managed exposure (primary).** The Drawdown Shield. Don't beat buy&hold on
  return; make holding *survivable*. Crypto's −75% drawdown is one almost nobody
  actually holds through; −46% with a stated ~29pt bull give-back is a real, sellable,
  honest proposition. This is validated (§8).
2. **The funding sleeve (secondary).** The one validated non-price signal (fade crowded
  funding, majors, pooled). Small, uncorrelated — run it *alongside* a hold core, not
  instead of it.
3. **Honesty as the moat.** Publishing "this does NOT beat hold" *is* the
  differentiator vs. 3Commas/Cryptohopper, which sell fantasy backtests. The
  walk-forward verdict is a product feature, not an embarrassment.

**Stop hunting signal. Ship risk management.**

---

## 10. Research Tool vs. Product Feature (important distinction)

This caused real confusion during the session and is worth stating plainly.

| | Research tools | Product feature |
|---|---|---|
| **What** | `--permtest`, `--xmom`, `--ddwf` | **Drawdown Shield** strategy |
| **Where** | `src/bin/ml_test.rs` only | `src/strategy_library.rs` → `catalog()`, id `drawdown_shield` |
| **Surface** | Terminal. **No API, no UI — by design.** | `GET /api/strategy-library` → frontend catalog / create-bot flow |
| **Audience** | You (the quant), to decide what to ship | End users, who select and deploy it |

`--ddwf` is the **validation instrument** that proves the Drawdown Shield works. The
**"Drawdown Shield (hold the trend, cash the rest)"** catalog template is the thing
users actually click. `--xmom` and `--permtest` produced negative/methodological
results, so they correctly have **nothing** to ship.

---

## 11. Reproduction

```bash
# Build (release — debug is ~10x slower at loading data)
cargo build --release --bin ml_test --target-dir target-local

# The product test — drawdown shield vs buy&hold, 18-coin universe
./target-local/release/ml_test --ddwf
./target-local/release/ml_test --ddwf --trend-bars 100     # 100-day MA instead of 200

# The momentum debunk (see the "WHERE IS THE EDGE?" block)
./target-local/release/ml_test --xmom

# IC + permutation significance floor for one symbol
./target-local/release/ml_test --permtest BTCUSDT

# Full mode list
./target-local/release/ml_test --help
```

---

## 12. Code Changes

| File | Change | Status |
|---|---|---|
| `src/research/ic.rs` | `permutation_ic()` + `PermIc` (circular-shift null) + 3 tests | ✅ tests pass |
| `src/bin/ml_test.rs` | `--permtest`, `--xmom` (+skip-decomp), `--ddwf` (+bull/bear split), `--help`, mode docs | ✅ builds |
| `src/research.rs` | `trend_filter_ma_bars` on `HistoricalIndicatorConfig` (serde default) + `Default` + carried through `to_model()` | ✅ builds |
| `src/trading/indicators.rs` | Removed duplicate `calculate_sma` (kept the guarded one) | ✅ builds |

**Backtest-parity fix:** `to_model()` previously hardcoded `trend_filter_ma_bars: None`,
which made the **user-facing backtest silently ignore the trend gate** (the reported
symptom: BTC backtest byte-identical with the gate off/400/4800). The field is now
carried through, so the backtest honors the gate. This converged with a parallel session
that had added the reader at `research.rs:3250`.

**Nothing committed.** `research.rs`, `indicators.rs`, `models/trading_bot.rs` are
co-edited by a parallel session — reconcile with `git diff` before committing.

---

## 13. Open Items

1. **Data-vs-signal timeframe units** for `trend_filter_ma_bars` — live counts
  signal-tf bars, `BacktestRules` counts data-tf bars. Deliberately **not** touched
  (upstream of `to_model`, actively owned elsewhere). Note: 400 on 1h ≈ 17d, **not**
  the validated 200d.
2. **End-to-end `historical_console` verification** that the gate now changes results.
3. **Pure-hold `bot_type`** — the validated mechanism is HOLD+gate; the live engine has
  no pure-hold mode (a `trend_follow` bot *trades* above the MA, which will not
  reproduce the DD cut).
4. **Frontend trace** — confirm the Drawdown Shield renders in the catalog, the
  create-bot flow accepts it, and it deploys.
5. **Quantify the bull lag on a bull-only window** (partially done via the bull/bear
  split; a dedicated 2023–24 window would sharpen the marketing claim).
6. **Permutation-test the Drawdown Shield's Sharpe** for completeness.

---

## 14. One-Paragraph Summary

We tested the two remaining unexplored research axes. **Cross-sectional momentum is not
real** — a skip-recent decomposition proved the apparent +15% was entirely 1-week
short-term continuation whose Sharpe merely matches BTC buy&hold, and it inverts to
−28% once you skip three weeks. **Permutation testing** now gives every future signal a
hard statistical floor using an autocorrelation-preserving null. And the **Drawdown
Shield is validated**: cash below a 200d MA plus vol-targeting cuts max drawdown from
74% to 46% on 18/18 coins and 86/90 walk-forward folds, in both bull and bear regimes,
at an honest cost of ~29 points of give-back during rallies and a lower Sharpe from
sitting in cash. The signal hunt is over; the product is risk management.

---

# Part V — Newer-Strategy Audit (2026-07-16)

_Five strategy sleeves added since the funding-fade work — **market making, grid, options
VRP short-vol, Donchian breakout, and Polymarket prediction-arbitrage** — were finally held
to the same bar as everything above (net of fees, walk-forward, vs buy&hold, deflated Sharpe,
willing to say no). Full write-ups live in `EpochalQuant_Bot/docs/`:_
- _`STRATEGY_PROFITABILITY_AUDIT_2026-07-16.md` — the pooled verdicts + correctness fixes._
- _`STRATEGY_REGIME_BREAKDOWN_2026-07-16.md` — the per-regime breakdown (folded into §B above)._
- _Tracked summary: `STRATEGY_RESEARCH_FINDINGS.md` §7._

## V.1 Pooled verdicts

| Strategy | Verdict | Numbers |
|---|---|---|
| **Market making** (bar-driven maker) | ❌ **FAIL** | Raw edge **negative before fees** (−1.4 to −0.2 bps/fill); net −1.2 to −2.4 bps; deflated Sharpe −8.3. 5-min realized range dwarfs any quotable spread → pure adverse selection. |
| **Grid** (spot mean-reversion) | ⚠️ **WEAK** | Tight grids breach to death; wide ±40% beats a down-market buy&hold 9/10 but deflated Sharpe −0.46 → fails the haircut. A drawdown tool. |
| **Options VRP** (put-skew iron condor) | ⚠️ **UNRATIFIED** | +18%/yr net, 89–100% win — but only **15 independent trades**, no vol-crash in-sample, asymmetric short-vol tail. |
| **Donchian** (Turtle breakout) | ⚠️ **MIXED** | Beats buy&hold on return by dodging alt drawdowns, but deflated Sharpe −0.87 → fails the haircut. |
| **Polymarket prediction-arb** | detector sound; **live executor bugs fixed** | Not backtestable offline (live-capture-bound). Fixed 3 money-losing live-path bugs (phantom-fill settlement, sell-before-mint, naked partials). |

**None is a validated fee-clearing return edge.** Consistent with Parts I–IV: the funding fade
remains the only ratified return edge; everything new is either a drawdown tool or a no.

## V.2 The regime breakdown (which conditions beat buy&hold)

The reason these are in §B's matrix. Held at a fixed config, annualized mean return conditional
on the market regime, pooled across 10 majors:

- **Grid** beats buy&hold in **ranges** (+18.7 vs +14.2 %/yr) *and* **downtrends** (−52.9 vs
  −194 %/yr); loses strong **uptrends** (+52 vs +282 — sells inventory into the rally). A
  range-and-bear tool.
- **Donchian** beats buy&hold in **downtrends** (−44 vs −194 %/yr) and bear years by exiting to
  cash; **loses ranges** (whipsaw, −45 vs +14) and lags the bull. A bear capital-preserver.
- **Options VRP** — the edge concentrates in **high-IV entries** (BTC +1.44 vs +0.27 %/trade;
  ETH +2.40 vs +1.37), exactly as selling rich variance premium should behave. Validates the
  z-gate; the blocker is sample size + untested tail, not the entry rule.
- **Market making** — **negative in every year, trend, and vol bucket**; no regime rescues it.

These slot straight into the master pattern (§B.0): grid and Donchian are two more ways to
**win by not losing** in falling/sideways markets while giving up the bull — the same defensive
signature as the Drawdown Shield, vol-gated MR, and adaptive re-tuning.

## V.4 Options structures + FUTURES long/short (2026-07-23) — the thesis gets a footnote

_Full write-up: `EpochalQuant_Bot/docs/OPTIONS_AND_FUTURES_RESULTS_2026-07-23.md`; tracked summary
in `STRATEGY_RESEARCH_FINDINGS.md` §8._

Two gaps were closed: options had been tested on **one** structure, and **every backtest in this
entire archive had been long-only.**

**Options — six structures swept (pooled BTC+ETH, offline, non-overlapping trades):** short 25Δ
strangle **+25.5%/yr**, put-skew condor **+19.9%**, symmetric condor +6.3%, short put +5.9% — but
short **ATM** straddle **−48.1%** and the long-vol control **−43.8%**. The entry rule is validated
(high-IV entries beat low-IV on both underlyings — *sell vol only when it's rich*) and the long-vol
control losing is the mirror you'd want. **But a premium that flips sign between a 25Δ strangle and
an ATM straddle is fragile, not robust.** Best cell = t+25.52 on **6 trades** (PSR 0.936 < 0.95).
Still **UNRATIFIED**, and now visibly structure-sensitive.

**Futures long/short — the one finding that qualifies §B.0.** Charging real funding on the signed
notional and letting Donchian short:

| regime | SPOT long-only | **FUT long+short** | buy&hold | bars |
|---|---:|---:|---:|---:|
| **downtrend** | −44.2 | **+31.4** ✅ | −194.0 | 4,664 |
| **range** | −44.6 | **−91.3** ❌ | +14.2 | 6,187 |
| uptrend | +164.9 | +102.0 | +281.9 | 4,049 |

**For the first time in this archive a strategy PROFITS in a bear (+31.4%/yr) instead of just losing
less.** The "defense only" master pattern was partly an artifact of never testing the short side. But
shorts double the whipsaw in **ranges** (−91.3%/yr), ranges outnumber downtrends, and so long/short
is *worse* overall (−57.9% vs +21.0%). Funding wasn't the cause — shorts were *credited* funding most
of the sample; crypto downside breaks simply V-reverse and squeeze them.

**Grid, made genuinely two-sided:** ±20% goes −41.2% → **+5.1%**, but ±40% goes +22.4% → **−8.1%** and
every futures Sharpe is ≈0 — proving the wide spot grid's "beats b&h 9/10" was **directional**
(bag-holding a bearish sample), not a grid edge. A clean false-positive catch.

**So §B.0 stands, with a footnote:** defense is still the deliverable, but **the short side is where
the unrealized upside lives** — locked behind a reliable regime gate, which §2.2 (regime throttle =
timing drag) and §2.4 (bandit ≤ equal-weight) both say has not been built. Treat "regime-gated
long/short" as the program's most valuable open **hypothesis**, not a result.

## V.3 Reproduction

```bash
cd EpochalQuant_Bot
cargo run --release --bin donchian_backtest       --target-dir target-local   # daily, fast
cargo run --release --bin options_offline_verdict --target-dir target-local   # daily, fast, offline
cargo run --release --bin grid_backtest           --target-dir target-local   # ~minutes (5m load)
cargo run --release --bin market_making_backtest  --target-dir target-local   # ~minutes (5m sim)
```
Each prints its pooled verdict followed by a per-year / per-trend / per-vol regime breakdown
(shared helper `src/backtest_regime.rs`). Status: uncommitted, not deployed.


