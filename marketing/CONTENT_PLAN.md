# EpochalQuant — YouTube Content Plan

_Created 2026-07-16. Marketing/user-acquisition plan built from the research corpus:
`TradingResearchResults.md` and `EpochalQuant_Bot/docs/STRATEGY_*_2026-07-16.md`._

---

## 0. The thesis (why this channel works)

> **The only crypto quant channel that shows you what DOESN'T work — with the code and the
> walk-forward verdict to prove it.**

Every competitor (3Commas, Cryptohopper, "I made $10k with this bot" channels) sells fantasy
backtests. We have **3.5 million backtests that failed** and the receipts on disk. The research
itself keeps concluding the same thing — *"Honesty is the moat."* So honesty is also the
**acquisition strategy**:

- Videos give away the rigor for free → build trust.
- The product is "the tool that runs this exact rigor for you, and won't let you deploy the
  fantasy you just watched me debunk."
- The two things we can honestly sell: the **Drawdown Shield** ("hold crypto without the −75%")
  and the **honest verdict engine** (the feature that says "this strategy FAILS rigor").

**Audience:** algo/quant-curious traders, people burned by bot scams, anyone who wants an honest
tool. Tone: rigorous, self-deprecating, "watch me kill my own results," never hype.

---

## 1. Content pillars

| Pillar | Purpose | Where it comes from |
|---|---|---|
| **The autopsies** (Series 1) | Credibility — "watch me disprove exciting things" | Parts I, IV, V |
| **The regime playbook** (Series 2) | Utility — "which strategy when" (screenshot-bait) | `STRATEGY_REGIME_BREAKDOWN` + §B |
| **The one real edge** (mini-arc) | Payoff — proof we're not just doom | Funding fade + OFI (Part II) |
| **Shorts** | Top-of-funnel — one stat per clip | pulled from whatever long video is live |

Rule: never go all-doom. Alternate a "here's what fails" video with a "here's what to actually
do" video every week.

---

## 2. The flagship (make first — pinned trailer)

**"I Ran 3.5 Million Crypto Backtests on a $200 GPU. They All Failed."**
Full shot-by-shot script: `marketing/flagship_video_script.md`. Part I is already the outline.
Beats: the dream → seed-randomness → the DOGE trap → the Monte Carlo false dawn → the locked
holdout kill (+63% → −42%) → deflated Sharpe ("best of 20,000 coin flips") → the twist (risk
management survived) → CTA.

---

## 3. Series 1 — "The Honest Quant" (autopsies)

| # | Title | Core beats | Product tie-in |
|---|---|---|---|
| 1 | **The Backtest Lie: How +63% Becomes −42%** | A holdout you look at twice isn't a holdout; leak vs lock | "Every backtest we show is on data the search never touched" |
| 2 | **The Stat That Kills 99% of Strategies (Deflated Sharpe)** | Sharpe 1.10 = best of 20k coin flips; faster search ⇒ harsher discount | Teaching video; establishes authority |
| 3 | **Market Making Loses — Before You Pay a Single Fee** | Raw edge negative pre-fee; 5m range dwarfs the spread; adverse selection; deflated −8.3 | "We test this so you don't run it" |
| 4 | **Iron Condors: Pennies in Front of a Steamroller** | +18%/yr, 89–100% win, BUT 15 trades, no vol-crash in sample; edge real only at high IV | honest verdict engine |
| 5 | **The One Crypto Edge I Could Actually Prove** | Funding fade t=3.36; why naive loses; risk wrapper makes it work; 2025 failure → OFI fix (−74→−9%) | The `funding_fade` product |
| 6 | **I Tested "Just Retune the Bot Constantly."** | Works — but only defensively; wins when asset falls, lags when it rises, <50% of months | adaptivity = crash avoidance |
| 7 | **Cross-Sectional Momentum: The Edge That Wasn't** | +15% collapsed to −10% on skip-recent; it was 1-week continuation | "watch me kill my own result" |
| 8★ | **My +25%/yr Options Strategy Was a Lie (I Deleted the Crashes)** | The strongest self-destruct arc yet — see below | honest verdict engine |

---

### ★ Featured video — "My +25%/yr Options Strategy Was a Lie (I Deleted the Crashes)"

The best self-destruct arc in the whole archive, because it happens *on camera* with a single data
change. Source: `docs/OPTIONS_CRASH_INCLUSIVE_RETEST_2026-07-23.md`.

**Hook (first 20s):** "I built an options strategy that made twenty-five percent a year selling
crypto volatility. Ninety-two percent win rate. A t-statistic of twenty-five — that's supposed to be
impossible. Then I added two months of data I'd been missing, and watched the whole thing die."

**Beats:**
1. The dream: short strangles / iron condors, +25.5%/yr, 89–100% win rates. "This looked *real*."
2. The tell I almost ignored: my volatility data started October 2023. **It didn't include LUNA. It
   didn't include FTX.** I was testing a crash strategy in the only window with no crash.
3. Fetch the missing history (show the DVOL spike to 114 on the LUNA and FTX dates — the visual).
4. **Re-run. The edge halves: +25.5% → +12.6%. The t-stat of 25.52 collapses to 0.70.** The "sign
   flip" mystery I was chasing? Also just an artifact of the missing data.
5. The twist / the *actual* edge: bucket by regime. It only makes money selling **expensive**
   volatility — specifically **after** a vol spike, not into a calm market. Half the trades were the
   losing kind. It's a regime strategy wearing an "always-on income" costume.
6. **The gut-punch (the stress test):** hold any naked seller through a −40% month — an ordinary
   crypto crash — and you lose **25–48% in that ONE trade.** The strategy makes +13%/yr. *One crash
   erases three-to-four years of "income."* Show the ladder. Then the fix: buy the wings and the same
   crash costs −9% instead of −45% — but now you barely out-earn zero. No free lunch: it's "cheap
   premium + capped tail" or "fat premium + a bomb."
7. **CTA:** "The reason I could catch this is the same reason our platform tests on data the strategy
   never saw — and re-tests when the window changes. A strategy that only works in the years you
   measured isn't a strategy. Link below."

**Why it converts:** it's the honesty brand in its purest form — you publicly kill your own best
number, and the lesson ("survivorship in your backtest window") is one *every* viewer has been
burned by without knowing it. Pairs with the flagship as "the small version of the same crime."

**Companion Short:** "This options strategy won 92% of the time. Then I added the two months it was
designed to lose in." (LUNA/FTX DVOL spike on screen.)

## 4. Series 2 — "Which Strategy When" (regime playbook — most shareable)

Lead line for the whole series: **nothing beats a bull except holding it — the edge is defense.**
(Reached five independent ways — that convergence is the punchline.)

| # | Title | Core beats | Thumbnail |
|---|---|---|---|
| 8 | **The Honest Crypto Strategy Cheat Sheet: Bull vs Bear vs Chop** | The full regime matrix; 5-way convergence on "defense not offense" | the matrix itself |
| 9 | **Grid Bots Are Secretly a Bear-Market Tool** | Grid beats B&H in ranges (+18.7 v +14.2) AND downtrends (−53 v −194); loses the bull | grid ✅ in bear |
| 10 | **Trend Following = Crash Insurance, Not Alpha** | Donchian beats B&H in downtrends (−44 v −194), whipsawed in chop; grid vs Donchian contrast | — |
| 11 | **Hold Crypto Without the −75% (Drawdown Shield)** | DD 74%→46% on 18/18 coins, 86/90 folds; honest ~29pt bull give-back | product hero |
| 12 | **What Actually Beats Buy & Hold in a Bull? (Nothing.)** | Every clever strategy lags a sustained bull — proven with our data | provocative |

---

## 5. Shorts bank (one stat each, 2–3×/week)

- "This strategy made +63% in a backtest and −42% in real life. Same code."
- "The winner and the loser had the same 27% win rate. Drawdown is the difference."
- "Your grid bot is a bear-market tool. Here's the proof." (matrix flash)
- "Nobody beats a bull market except holding it. I ran the numbers."
- "Market making loses money before you pay a single fee."
- "3.5 million backtests. Zero survived the honest test."
- "A Sharpe of 1.10 means nothing if you tried 20,000 strategies."
- "Every crypto bot channel lies about this one thing." (backtest vs walk-forward)
- "I built a CUDA backtester to find the edge. It proved there wasn't one."
- "Iron condors win 90% of the time — until the 10% ends you."

---

## 6. The funnel (how a view becomes a user)

Build the same ending into every video:

1. **The honest verdict** (the free value you just gave). →
2. **"This is the exact walk-forward test our platform runs on every strategy before it lets you
   go live — so you never deploy the fantasy you just watched me debunk."** →
3. **Lead magnet:** a public "honest backtest report" page + the research docs (Part I is already
   a lead magnet). CTA: *"Free honest backtest of any strategy."* →
4. **The moat line:** *"3Commas shows you a backtest. We show you the walk-forward verdict —
   including when the answer is no."*

Two features these videos pre-sell:
- **Drawdown Shield** — "hold crypto without the −75%" (validated, shippable).
- **Honest verdict engine** — the thing that says "FAILS rigor." Our brand as a feature.

---

## 7. Cadence & production

- **Order:** flagship first (pin it). Then alternate Series 1 / Series 2 weekly. Save the funding
  fade + OFI as a two-parter — it's the only *positive* story, lands hardest after you've proven
  you'll say no.
- **Cadence:** 1 long video/week + 2–3 shorts/week (pulled from the current long video).
- **Format:** screen-record the actual terminal output and the docs — the raw numbers on disk
  *are* the proof; showing them is the whole brand. Hero videos 10–15 min, autopsies 6–10.
- **Recurring visual motifs:** the regime matrix, the "search → holdout" before/after number, the
  deflated-Sharpe ≈ 0 reveal.
- **Never:** a title or thumbnail that promises a profit you can't show a walk-forward for. The
  honesty brand dies the first time a title lies.

---

## 8. Reusable proof assets (already on disk — screen-record these)

| Claim in a video | Where the receipt lives |
|---|---|
| +63% → −42% locked holdout | `saved_results/STRATEGY_REGISTRY.md` (Part I/III) |
| Deflated Sharpe ≈ 0 across 20k configs | `saved_results/STRATEGY_REGISTRY.md` |
| Seed-randomness (different winners) | `saved_results/mtf_2026-05-30/5m_s{0,1,2}/` |
| Drawdown Shield 74%→46%, 86/90 folds | Part IV §8 / `RESEARCH_2026-07-15_*.md` |
| Grid/Donchian/MM/options regime tables | `EpochalQuant_Bot/docs/STRATEGY_REGIME_BREAKDOWN_2026-07-16.md` |
| Funding fade t=3.36 + OFI −74→−9% | `STRATEGY_RESEARCH_FINDINGS.md` §2 |

⚠️ `saved_results/` and `past_data/` are gitignored and exist on one machine only — back them up
before you film; `git clean -xfd` destroys the proof.
