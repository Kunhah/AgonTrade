# EpochalQuant — Complete Strategy Research (Single-File Master)

**Compiled 2026-07-23.** This is the one file that gathers **everything** from the strategy
profitability work: every strategy tested, when each profits and when it doesn't, across 18 coins and
every market regime, plus the options deep-dive, the futures long/short results, known issues, the
marketing angle, and a full manifest of the detailed docs and code. It is self-contained for the
findings; the linked docs hold the full derivations.

> **Companion files:** `TradingResearchResults.md` (the earlier research: GPU search, funding fade,
> drawdown shield — with a market-moments synthesis) and `EpochalQuant_Bot/STRATEGY_RESEARCH_FINDINGS.md`
> (the tracked, canonical findings log). This file is the 2026-07 strategy-audit capstone.

---

## 1. The one-screen verdict

Nothing here beats simply holding crypto in a bull market. The reliable edge is **defense** (losing
less in bears, harvesting ranges) plus one small genuine signal. Every "exciting" result that looked
like offense was killed by honest testing.

| Strategy | Verdict | Profits in… | Loses in… | Tested on |
|---|---|---|---|---|
| **Funding fade** (fade crowded BTC/ETH funding) | ✅ **the one real edge** (t=3.36) | crowding reversals, up or down | sustained trend (2025) unless OFI-filtered | BTC/ETH |
| **Drawdown Shield** (cash below slow MA + vol-target) | ✅ **validated defense** (DD 74%→46%) | — (it's a raincoat) | lags a strong bull | 18 coins |
| **Grid — spot** | ⚠️ range tool, fails haircut | **ranges** (positive 16/18, beats hold ~9/18) | uptrends (lags); downtrends (loses, but < hold) | 18 coins |
| **Donchian — spot** | ⚠️ bear-defense, fails haircut | *loses-less* in downtrends (beats hold 18/18) | ranges (chopped 0/18) | 18 coins |
| **Donchian — futures long/short** | ⚠️ real bear engine + range bomb | **downtrends OUTRIGHT +30–150%/yr on ~13/18** | ranges (−45 to −182%, all 18) | 18 coins |
| **Grid — futures 2-sided** | ❌ no edge (Sharpe ≈ 0) | nothing consistent | — | 18 coins |
| **Options short-vol** (strangle/condor) | ⚠️ unratified, small + fat tail | high-IV / post-spike entries | crashes (−25 to −50% single month) | BTC/ETH |
| **Long straddle** (buying vol) | ❌ lead killed (fails walk-forward) | "buy after quiet" — in-sample only | out-of-sample (−57%/yr) | BTC/ETH |
| **Market making** (bar-driven) | ❌ dead | *nothing* | every regime (neg before fees) | 10 coins |
| **Polymarket arb** | detector OK; live-path bugs fixed | (not backtestable offline) | live-capture race | live-only |

**The map in one sentence:** *hold the bull, grid the chop, short the bear if you can time it, sell
vol only when it's rich, and don't expect any of it to beat buy-and-hold outright — the edge in this
market is defense, not prophecy.*

---

## 2. Market making — dead in every condition

Bar-driven two-sided quoting. Tested per-fill in bps of traded notional, bracketed fill model
(conservative "through" vs optimistic "touch"), net of 1 bp maker fee.

- **Raw edge is NEGATIVE before a cent of fees** at every spread (−1.4 bps/fill at 2 bp, −0.2 at 80 bp).
- Net −1.2 to −2.4 bps/fill; pooled Sharpe −16 to −0.7; **deflated Sharpe −8.3, PSR 0**.
- **Negative in every year, trend, and vol bucket** — no regime rescues it.
- **Why:** a 5-minute bar's realized range (tens of bps) dwarfs any spread you'd quote, so you only
  ever get filled when price is running you over — pure adverse selection. You'd need queue priority,
  maker rebates, or a spread wider than short-horizon realized vol; a bar-driven maker has none.

**Verdict: ❌ FAIL, unconditionally.** _(Detail: `docs/STRATEGY_PROFITABILITY_AUDIT_2026-07-16.md`.)_

---

## 3. Grid — the range specialist (confirmed on 18 coins)

Sequential static grids, daily bars, net of fees. Long-biased mean-reversion: buy dips, sell bounces,
halt on a stop breach.

**Spot grid ±40%, annualized mean return by regime (per coin, `*` = beats buy&hold):**

- **Range:** **positive on 16 of 18 coins** (+10% to +35%/yr), beats buy&hold on ~9. *This is its home
  turf* — it harvests oscillation while a holder sits still.
- **Downtrend:** loses on all (−28% to −87%) but **beats buy&hold 18/18** (loses less than holding).
- **Uptrend:** positive everywhere (+9% to +118%) but **lags** buy&hold (sells its coins into the rally).

**Pooled verdict:** tight grids FAIL (breach to death); wide ±40% beats a down-market buy&hold 9/10 but
**deflated Sharpe −0.46 → fails the multiple-testing haircut.** A drawdown/range tool, not alpha.

**Futures two-sided grid:** pooled Sharpe **−0.00 / +0.10 / −0.12** across widths — statistically
nothing. This **proves the wide spot grid's "win" was directional** (bag-holding a long through a
bearish sample); make it genuinely two-sided and the edge vanishes.

**Verdict: ⚠️ WEAK.** Real property = harvesting ranges; no haircut-proof return edge.

---

## 4. Donchian (trend-following) — bear-defense, and the futures short side

Classic Turtle breakout, daily bars, net of 10 bps taker round-trip.

**Spot (long-only), by regime, all 18 coins consistent:**
- **Downtrend:** loses on nearly every coin but **beats buy&hold 18/18** — exits to cash, eats less crash.
- **Range:** loses **18/18**, beats buy&hold **0/18** — whipsawed by false breakouts everywhere.
- **Uptrend:** +50% to +360% but never beats holding.
- Pooled **deflated Sharpe −0.87 → fails the haircut.** Verdict: bear-defense, not alpha.

**Futures (long + short, charged REAL funding) — the standout new result:**

| regime | SPOT long-only | **FUT long+short** | buy&hold |
|---|---:|---:|---:|
| **downtrend** | −44% (avg) | **+31 to +151% on ~13/18 coins** ✅ | −194% |
| **range** | −45% | **−45 to −182% on ALL 18** ❌ | +14% |
| uptrend | +165% | +100% (lags) | +282% |

- **For the first time in the whole research program, a strategy PROFITS in a bear** (not just loses
  less) — on ~70% of coins. The 5 it doesn't rescue (LINK, LTC, DOT, FIL, XLM) have choppier downtrends.
- **But shorting makes ranges catastrophic on 100% of coins** — every false breakdown now costs a
  losing short too.
- Funding is **not** the culprit — shorts were *credited* funding most of the sample and still lost;
  it's pure price behaviour (crypto downside V-reverses and squeezes shorts).

**Verdict: ⚠️ a genuine bear-market profit engine bolted to a range-market bomb.** The upside is real;
capturing it needs reliable trend-vs-range timing — the unsolved problem. _(Detail:
`docs/OPTIONS_AND_FUTURES_RESULTS_2026-07-23.md`, `docs/MASTER_CROSS_COIN_REGIME_2026-07-23.md`.)_

---

## 5. Options — the full deep-dive (BTC/ETH only; they have an implied-vol index)

Selling options = **running an insurance company**: collect premiums, pay out in crashes. We tested six
structures, extended the data to include the LUNA + FTX crashes, ran a stress test, and measured tail
risk. Six dedicated docs; the essentials:

### 5a. The five "policies" and their results

_(HONEST window = 4.25y including crashes. Insuring $10,000 of BTC exposure per month.)_

| Policy | What it is | ann NET | Premium | −40% crash month | Blow-up |
|---|---|---:|---:|---:|---|
| short strangle 25Δ | sell far-out call+put | **+12.6%** | ~$500 | **−$2,400** | uncapped |
| put-skew condor | strangle + you buy backup wings | +7.4% | ~$340 | −$900 | capped |
| symmetric condor 20Δ | even-further-out + wings | 0.0% | ~$200 | −$500 | capped |
| short straddle ATM | sell at-the-money call+put | −8.7% | ~$1,300 | −$2,700 | uncapped |
| LONG straddle ATM | you BUY insurance (control) | −62.3% | you PAY ~$1,300 | +$2,700 | it's a hedge |

**The iron law:** *the premium you collect is exactly your pay for the crash risk you carry.* Sell
closer to the money (fat premium) → bigger hidden bomb. Buy a seatbelt (condor) → income shrinks to
nothing. No structure is both juicy and safe — the market prices risk correctly.

### 5b. Extending the data halved the "edge" and exposed the fake stats

The original test ran on a **calm window with no crashes** (like judging a hurricane insurer during a
decade of good weather). Pulling DVOL back to 2021 to include LUNA + FTX:
- Short strangle **+25.5% → +12.6%/yr**; put-skew condor **+19.9% → +7.4%**.
- The "impossible" ETH cell **t = +25.52 → +0.70** — confirmed a small-sample artifact.
- The ATM/OTM "sign flip" mystery **dissolved** (−48% → −8.7%): it was the *window*, not the structures.
  Mechanically, the ATM straddle just stops out **29% of the time (vs 8%)** because its fat premium
  makes the 200% stop a −25% event and its breakevens are narrow.

### 5c. The stress test — what the 90% win rate hides

Terminal PnL if the month ends x% away, **held to expiry** (a daily stop doesn't save you in a gap):

| Structure | −60% | −40% | 0% | +40% |
|---|---:|---:|---:|---:|
| naked sellers (strangle/straddle/put) | −44 to −48% | −24 to −28% | +4 to +13% | −19 to −24% |
| defined-risk condors | −5 to −9% | −5 to −9% | +2 to +4% | −6 to −7% |
| long straddle (control) | **+47%** | +27% | −13% | +24% |

**A single −40% month erases 3–4 years of a naked seller's premium.** Only the condors (which buy
protection) survive — and they barely out-earn zero. Tail stats confirm it: short-vol returns are
heavily **left-skewed** (skew −0.8 to −3.0, fat tails); for the strangle **one loss = 6.7 wins**.

### 5d. When options actually profit

**Sell rich implied vol, in the aftermath of a spike.** High-IV entries beat low-IV in 10 of 12 cells
(BTC strangle +2.98% vs −0.63%); turbulent-regime entries pay best (you're selling *after* fear spiked
and vol is about to revert down). Crucial: *sell rich vol after panic, never sell into the crash.* The
long-vol control losing −62% confirms the premium genuinely belongs to the seller.

**Verdict: ⚠️ UNRATIFIED.** Real but small premium with an uncapped crash tail. If ever shipped: the
**defined-risk (condor) version only, sized for a −40% gap, framed as "small premium, capped tail" —
never as income.** _(Detail: `OPTIONS_FIVE_POLICIES_DETAILED`, `OPTIONS_CRASH_INCLUSIVE_RETEST`,
`OPTIONS_STRUCTURES_EXPLAINED`.)_

---

## 6. Long straddle (buying vol) — the lead we chased and killed

Buying vol loses on average (the seller holds the edge). We hunted for any condition where it profits.

- **The pattern found (economically sensible):** buy vol **after unusual calm/compression** — vol
  mean-reverts, so quiet precedes moves. Low recent-move tercile: +29%/yr in-sample. (Notably: cheap
  *implied* vol did NOT work — only low *realized* vol; cheap insurance is cheap for a reason.) It's
  the mirror of the sellers (sell after a spike, buy after calm).
- **Per-coin:** flips positive on both coins (BTC +35%/yr strong, ETH +4% marginal), both 60% win —
  directionally consistent.
- **Walk-forward (train 60% / test 40%):** the best in-sample filter **lost −57%/yr out-of-sample.** ❌

**Verdict: ❌ the lead does NOT survive the honest test** — an in-sample pattern that collapses
out-of-sample, exactly like the options "+25%" and the GPU search's 400 "winners." A clean kill.
_(Detail: `docs/LONG_STRADDLE_SEARCH_2026-07-23.md`.)_

---

## 7. Polymarket prediction-arb — not backtestable, live-path bugs fixed

Profitability is a live capture-race question (no historical order books on disk), so it can't be
backtested. The detector is sound and fee-honest. The **live executor** (triple-gated OFF, signing
unverified) had three money-losing bugs, now fixed:
1. **Phantom-fill settlement** — a killed FOK returns HTTP 200 and was treated as filled → settled
   against a set we didn't hold. Fixed: fail-closed `ClobFill{matched}` (+test); on-chain step only
   after all legs confirm.
2. **Sell-before-mint** — reordered so the split (mint) precedes the sells.
3. **Naked partials** — now abort loudly for manual unwind instead of proceeding.

**Verdict:** paper detector safe; live path safer but must not touch funds until signing is diffed vs
`py-clob-client`. _(Files: `EpochalQuant_Arbitrage/exchanges/polymarket_exec.rs`, `polymarket.rs`.)_

---

## 8. The cross-cutting conclusions (proven on 18 coins, not 2)

1. **Every regime pattern is robust across the universe** — grids → ranges, trend-following →
   downtrends, everything lags a strong uptrend. Not BTC/ETH artifacts.
2. **Nothing beats holding a strong uptrend** on any coin.
3. **The futures short side is the biggest genuine upside found** (+30 to +150%/yr in bears on ~70% of
   coins) but is inseparable from a range-market disaster → lives or dies on regime timing.
4. **Every "exciting" result was killed by harder testing** — the grid's win (directional), the
   options "+25%" (no crash in window), the long-straddle lead (fails walk-forward). This is the
   machinery working.
5. **Why "just trade the right conditions" keeps failing:** you only see the regime in the rear-view
   mirror; the detector is itself a coin-flip (we measured regime throttles as *net timing drag* and
   the bandit allocator *≤ equal-weight*); and for options specifically, **the signal to sell (fat
   premiums) is nearly the same as the signal of danger (a crash brewing).**
6. **The only ratified return edge remains the funding fade.** Everything else is a regime-specific
   defensive tool or an unproven lead.

---

## 9. Known issues / honest caveats

- **Options verdict-gate bug:** `options_offline_verdict` prints "PASS" by keying off the *best-of-12*
  cell — the exact multiple-comparison trap it should prevent. The honest verdict is UNRATIFIED; the
  gate needs tightening (require the median cell, or a min-n). **Not yet fixed.**
- **Futures = spot-as-perp-proxy:** only BTC/ETH/SOL have true `perp_5m`; the futures tests trade the
  spot series as a perp proxy (basis is small) while charging **real** funding. Slightly optimistic on
  basis, honest on the dominant perp cost.
- **Options are BTC/ETH only** — no implied-vol index on disk for other coins.
- **DVOL data was overwritten** with the extended 2021→2026 history; originals kept as
  `past_data/macro/DVOL_{BTC,ETH}.csv.bak`.
- **Small samples on options/long-straddle** (~15–30 independent trades) — the binding constraint on
  ratifying any monthly options strategy.
- **A parallel session** was editing `market_filter.rs` / polymarket data files concurrently; those
  are not part of this work.

---

## 10. Full manifest — where everything lives

### Detailed research docs (`EpochalQuant_Bot/docs/`)
| File | Covers |
|---|---|
| `STRATEGY_PROFITABILITY_AUDIT_2026-07-16.md` | Pooled verdicts: MM, grid, options, Donchian, Polymarket + correctness fixes |
| `STRATEGY_REGIME_BREAKDOWN_2026-07-16.md` | First per-regime breakdown (which conditions beat buy&hold) |
| `OPTIONS_AND_FUTURES_RESULTS_2026-07-23.md` | Options 6-structure sweep + futures long/short |
| `OPTIONS_CRASH_INCLUSIVE_RETEST_2026-07-23.md` | DVOL extended to include crashes; stress ladder; tail stats |
| `OPTIONS_FIVE_POLICIES_DETAILED_2026-07-23.md` | Deep detail on each of the 5 structures ($10k example) |
| `OPTIONS_STRUCTURES_EXPLAINED_2026-07-23.md` | Plain-English "why" + "why timing doesn't work" |
| `LONG_STRADDLE_SEARCH_2026-07-23.md` | Can buying vol profit? (the killed lead) |
| `MASTER_CROSS_COIN_REGIME_2026-07-23.md` | 18-coin per-coin × regime capstone |

### Tracked / top-level
- `EpochalQuant_Bot/STRATEGY_RESEARCH_FINDINGS.md` — canonical findings log (§7 audit, §8 options/futures)
- `TradingResearchResults.md` — earlier program (GPU search, funding, shield) + market-moments synthesis
- `STRATEGY_RESEARCH_COMPLETE.md` — **this file**

### Code (`EpochalQuant_Bot/src/`)
| File | What it is |
|---|---|
| `backtest_regime.rs` | Shared regime/calendar slicing helper (year, trend, vol labels; Bucket) |
| `backtest_futures.rs` | Funding loader + per-bar funding cost (+2 tests) |
| `bin/market_making_backtest.rs` | Honest maker backtest (bracketed fills, per-regime) |
| `bin/grid_backtest.rs` | Spot + futures two-sided grid; per-coin regime tables |
| `bin/donchian_backtest.rs` | Spot long-only + futures long/short; per-coin regime tables |
| `bin/options_offline_verdict.rs` | 6-structure sweep, stress ladder, tail stats, exit diagnosis |
| `bin/long_straddle_search.rs` | Long-vol filter sweep + per-coin + walk-forward |
| `scripts/fetch_dvol.py` | Pull full Deribit DVOL history into `past_data/macro/` |

### Marketing (`marketing/`)
- `CONTENT_PLAN.md` — YouTube plan (channel thesis, 12 videos, shorts, funnel) with options-tail video #8
- `flagship_video_script.md` — shot-by-shot script for the "3.5M backtests" flagship
- `UPSELL_MAP.md` — (parallel work)

### Arbitrage repo (`EpochalQuant_Arbitrage/`)
- `exchanges/polymarket_exec.rs`, `polymarket.rs` — live-path bug fixes + fail-closed fill detection

---

## 11. Reproduce everything

```bash
cd EpochalQuant_Bot
# strategy backtests (all read only past_data/, print per-coin + per-regime)
cargo run --release --bin market_making_backtest  --target-dir target-local
cargo run --release --bin grid_backtest           --target-dir target-local  # 18 coins, spot + futures
cargo run --release --bin donchian_backtest       --target-dir target-local  # 18 coins, spot + futures L/S
cargo run --release --bin options_offline_verdict --target-dir target-local  # BTC/ETH, 6 structures + stress + tail
cargo run --release --bin long_straddle_search    --target-dir target-local  # per-coin + walk-forward
# refresh implied-vol data first if needed:
python3 scripts/fetch_dvol.py

# arbitrage repo
cd ../EpochalQuant_Arbitrage && cargo test --lib   # 188 + polymarket fill-detection test
```

**Status:** everything uncommitted, nothing deployed. `past_data/` and `saved_results/` are gitignored
and exist on this machine only — back them up before any `git clean`.
