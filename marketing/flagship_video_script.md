# Flagship Video Script — "I Ran 3.5 Million Crypto Backtests. They All Failed."

_Runtime target: 11–13 min. Source: `TradingResearchResults.md` Part I. Every on-screen number
is real and lives on disk in `saved_results/` — screen-record the actual files, don't recreate
them in a slide (the rawness IS the proof). VO = voiceover; OST = on-screen text; B-ROLL /
SCREEN = what's showing._

**Working title (pick one):**
- "I Ran 3.5 Million Crypto Backtests on a $200 GPU. They All Failed."
- "3,500,000 Backtests Found Nothing. Here's What That Taught Me."

**Thumbnail:** a terminal showing `761 configs/sec` + big text **"3.5 MILLION → $0"**. Your face
optional; the number does the work.

---

## 0. COLD OPEN — the hook (0:00–0:35)

> **The first 15 seconds decide everything. Lead with the twist, not the setup.**

**SCREEN:** fast cuts of the CUDA kernel launching — `Launching kernel: grid=11719 blocks × 256 threads`, the sweep log scrolling, `761 configs/sec`.

**VO:**
"I spent months building a GPU backtester to find a crypto trading strategy that actually works.
I tested three and a half million of them. And I want to show you the exact moment I realized
every single one was worthless — including the one that made sixty-three percent."

**OST (hard cut to a stark card):** `DOGE: +63.2% → −42%`

**VO:**
"Same strategy. Same code. That first number is the backtest. The second is what happened on
data it had never seen. This video is how I found the gap between them — and the one boring thing
that survived when everything exciting died."

**OST:** channel title card / logo (0.5s), then straight into Act 1. **No long intro. Keep moving.**

---

## 1. ACT 1 — The dream, and the first crack (0:35–2:30)

**SCREEN:** the GTX 1060, `nvidia-smi`, the sweep starting.

**VO:**
"Here's the fantasy every crypto bot seller is running on. Computers are fast. Markets have
patterns. So just… try every strategy, keep the ones that made money. I had a GTX 1060 — a
two-hundred-dollar gaming card — running seven hundred and sixty-one full backtests per second.
If an edge existed in indicator strategies, brute force would find it."

**SCREEN:** the three seed folders `5m_s0/`, `5m_s1/`, `5m_s2/`.

**VO:**
"So I ran the exact same search three times. The *only* thing I changed was the random seed —
which configurations the search happened to sample. If there's a real edge, the same strategies
should survive every time. Watch what actually happened."

**OST (table, build row by row):**
| RNG seed | Symbols that survived |
|---|---|
| seed 0 | SOL, DOGE, DOT, **LTC** |
| seed 1 | SOL, DOGE, DOT, **AVAX** |

**VO:**
"LTC wins on seed zero and vanishes on seed one. AVAX does the opposite. And the survivors don't
even agree with *themselves* —"

**OST:**
| SOL | seed 0 | seed 1 |
|---|---|---|
| strategy | `trend_follow` | `adaptive` |
| holdout return | +3.93% | +0.83% |

**VO:**
"Same coin, same data, two completely different 'winning' strategies. This isn't an edge. This is
the search finding whatever fit the noise in the sample it happened to draw. That was the first
crack — and I did what everyone does. I assumed it was a *resolution* problem, moved to cleaner
one-hour data, and threw more compute at it."

---

## 2. ACT 2 — The trap (2:30–4:45)

**SCREEN:** the real `sweep.log` — `trials=500000 segments=6`, `Kernel finished in 656864 ms`.

**VO:**
"Five hundred thousand configurations per coin. Three million GPU threads each. Ranked so you
can't win by overfitting one half of the data. Here is the single best strategy out of half a
million on Bitcoin."

**OST (dramatic single row):** `rank 1 — IS +0.10% / OOS +0.07%`

**VO (beat, let it land):**
"A tenth of a percent. Out of five hundred thousand tries, the champion made basically nothing.
That's not failure — that's the sound of an empty search space. There was nothing in it to find.
But then I looked at DOGE, and this is the trap that gets *everyone*."

**OST:** `DOGE rank 1 — OOS +42.19% — max drawdown 75.74%`

**VO:**
"Plus forty-two percent out of sample! Except… a seventy-six percent drawdown. My ranking metric
didn't include drawdown at all — so it happily 'won' by riding an eighty-percent collapse and
recovering. The number was real. It was also completely useless. And here's the part that should
have stopped me: I scored the twelve strategies my own product was already advertising—"

**OST:** `Shipped catalog, scored honestly: 12 of 12 FRAGILE`

**VO:**
"Every one of them. Fragile. The strategies I was shipping didn't survive their own test."

---

## 3. ACT 3 — The false dawn (4:45–6:45)

**VO:**
"So I rebuilt the whole thing to be honest. Seven random seeds. Seventeen months of data reserved
and never allowed into the ranking. Gates on drawdown, on beating buy-and-hold, on Monte Carlo
profit probability. And this time…"

**SCREEN:** the honest catalog table from `honest_search_2026-05-29/SUMMARY.md`.

**OST (build):**
| coin | return | maxDD | Sharpe | MC 1y |
|---|---|---|---|---|
| DOGE | +63.2% | 11.3% | 1.10 | 67% |
| SOL | +30.7% | 6.0% | 1.12 | 59% |

**VO:**
"It worked. Sharpe above one. Drawdown in the teens — not eighty, the *teens*. Monte Carlo saying
two-thirds odds of profit. Positive on seventeen months of held-out data. Every box I knew how to
check, checked. And it was even honest about failure — Bitcoin, Ethereum, and BNB were pulled
outright, no qualifying strategy across seven hundred thousand tries. I checked the engine against
production: final-balance gap, zero percent. It wasn't a bug. I thought I'd found it. I was about
to ship it."

**OST (quiet, ominous):** "There was one hole left."

---

## 4. ACT 4 — The kill (6:45–9:15)

**VO:**
"Here's the subtle thing that makes this whole story worth telling. I reserved those seventeen
months from *ranking*. But I ran the search seven times and kept what survived. And the moment you
select across runs by holdout performance… the holdout becomes part of the target. It had leaked.
Slowly, quietly, but it leaked. So I did the one thing I hadn't: I locked twenty percent of the
data away *before the search started*. Sealed it. Touched it exactly once, at the very end. Plus a
deflated Sharpe ratio — a stat that corrects your Sharpe for how many configurations you tried.
Here's the verdict, straight from the registry."

**SCREEN:** the verbatim block from `STRATEGY_REGISTRY.md`.

**OST:**
`0 of 400 winners pass on ANY symbol.`
`DOGE +63.2% → −42% to −49% on the locked holdout.`
`Deflated Sharpe ≤ ~0 everywhere.`

**VO (slow):**
"Zero. Out of four hundred winners, across eight coins, not one survived data the search had never
touched. DOGE — the plus-sixty-three-percent strategy — lost forty-two percent. And the deflated
Sharpe is the technical heart of it. It says: given that you tried twenty thousand configurations,
a Sharpe of one-point-one is *exactly* what you'd expect from the luckiest of twenty thousand coin
flips. The number was never wrong. It just never meant anything."

**OST:** "The search was measuring its own thoroughness. Not the market."

**VO:**
"And it wasn't one test. Shorting strategies — zero survived a recurrence check. Multiple
timeframes — fifteen-minute, one-hour, four-hour — zero survivors on the majors. An Ethereum
strategy that showed a hundred and twenty-eight percent? One lucky in-sample fold; honest rolling
tests gave minus five. Five independent angles. Same answer."

---

## 5. THE TWIST — what survived (9:15–11:15)

**VO:**
"But the program didn't end at zero. Because the same brutal machine that disproved everything
exciting also found the two things that are actually real — and they're not what anyone wants to
hear."

**SCREEN:** the Drawdown-Shield aggregate — `hold 74% → shield 46%`, `DD cut on 18/18 coins, 86/90 folds`.

**VO:**
"The first is risk management. Hold the asset above a slow moving average, go to cash below it,
and size down when volatility spikes. It doesn't beat buy-and-hold on Sharpe. What it does is cut
crypto's seventy-four-percent drawdown to forty-six — on eighteen out of eighteen coins, eighty-six
out of ninety walk-forward tests. It doesn't make you rich. It makes holding *survivable*. That's
the honest claim."

**SCREEN:** the funding-fade result — `t = 3.36, net Sharpe ~1.15`.

**VO:**
"And the second — the only fee-clearing directional edge in the entire archive — is fading crowded
funding on Bitcoin and Ethereum. Small. Majors only. Needs pooling to even show up. But real,
statistically, after costs."

**OST:** "The only thing that survived honest testing was risk management. Not signal."

**VO:**
"That's the whole story. The exciting stuff — the indicators, the momentum, the brute-forced
'winners' — was noise dressed up as an edge by a machine fast enough to fool me three and a half
million times. The boring stuff — don't lose too much, and one small real signal — survived
everything I could throw at it."

---

## 6. CTA — the ask (11:15–12:15)

**VO:**
"Here's why I'm telling you all this instead of selling you the plus-sixty-three-percent bot. Every
other tool shows you a backtest. A backtest is the easiest number in finance to fake — I just faked
one at you for six minutes. What actually matters is the walk-forward verdict on data the search
never saw. So that's what we built: a platform that runs *this exact test* on every strategy, and
tells you when the answer is no — because it usually is."

**OST:** the moat line — "3Commas shows you a backtest. We show you the walk-forward verdict."

**VO:**
"If you want to see the honest verdict on a strategy you're running — including the ones I
disproved here — the link's in the description. And if this saved you from one fake backtest,
subscribe. The next video is the strategy that *does* work in a bear market, with the same receipts.
I'll see you there."

**OST:** end card — subscribe + link + "Next: The Only Honest Crypto Strategy Cheat Sheet."

---

## Production checklist

- [ ] Screen-record the *real* files: `sweep.log`, the seed folders, `STRATEGY_REGISTRY.md` verdict block, the Drawdown-Shield aggregate. Raw terminal > polished slides.
- [ ] Every OST number matches disk exactly (this is the brand — one wrong number and the honesty pitch dies).
- [ ] Hook is ≤15s to the "+63% → −42%" reveal. Cut any setup that delays it.
- [ ] Pace Act 4 slowly — the "0 of 400" and deflated-Sharpe lines need silence to land.
- [ ] CTA promises only what you can show a walk-forward for. No fake profit claims, ever.
- [ ] Back up `saved_results/` before filming — it's gitignored, one machine only.
