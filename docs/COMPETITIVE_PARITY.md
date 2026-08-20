# Closing the gap: Chart Detector and DCT Alpha

Status: **implemented, undeployed**
Date: 2026-08-19
Scope: `EpochalQuant_Bot/src/trading/{patterns,playbook,education}.rs`,
`EpochalQuant_Bot/src/market/**`, `EpochalQuant_Bot/src/api/{alpha,chart_reader}.rs`,
and the `EpochalQuant_Vision` mobile client.

---

## 1. What was asked and what was built

Two competitors, two different products:

* **Chart Detector AI / ChartView** (`com.chartview.app`) — the direct
  competitor to Vision. Photograph a chart, get pattern names, support and
  resistance, trend and volatility reads, an AI-written strategy, news for the
  asset, history, an education mode, and four languages.
* **DCT Alpha** (`dctalpha.com`) — a crypto analytics terminal: liquidity and
  liquidation heatmaps, order flow, open interest and funding, whale and
  on-chain reads, scanners, quant signals, AI briefings, roughly a hundred
  tools.

Both feature sets are now implemented. The difference is not the feature list —
it is that **every number here says where it came from and what would falsify
it**, which is the platform's existing position (`POSITIONING.md`) applied to a
category that does not normally do it.

Roughly 14 000 lines of new library code, 43 new HTTP endpoints, and 6 new
screens in the mobile app.

---

## 2. Chart Detector — feature by feature

| Their feature | Ours | Where |
|---|---|---|
| Photograph a chart | Already shipped | `vision::read_chart` |
| Pattern detection ("Head and Shoulders, 87%") | 22 classical shapes with **geometric fit error and symmetry instead of a confidence percentage** | `trading::patterns::analyze` |
| Candlestick recognition | 27 formations, each reported **with whether its context holds** — a hammer in an uptrend is named a hanging man and says so | `trading::patterns::detect_candlesticks` |
| Support and resistance | Pivot clustering with touch counts, zone half-width, age and a strength score | `patterns::detect_levels` |
| Trend lines | Least-squares through recent pivots, with touch count and fit | `patterns::detect_trendlines` |
| Trend analysis | Swing structure (HH/HL/LH/LL) plus invariant descriptive statistics | `patterns::describe_structure` |
| Volatility assessment | Latest bar range against the median, plus a percentile against the window's own history | `MarketStructure::volatility_ratio`, `volatility_percentile` |
| Volume analysis | Volume ratio, and per-pattern volume behaviour typed as data rather than prose | `patterns::VolumeBehaviour` |
| Market sentiment | `balance_score`, a published weighted sum of four invariant readings — **named "balance" rather than "sentiment" because nobody was surveyed** | `MarketStructure::balance_score` |
| AI-generated trading strategy | A deterministic rules-based plan: bias, entry, stop, targets, reward-to-risk, sizing formula — **plus the checks it passed or failed and the case against it** | `trading::playbook::build_plan` |
| Long / short / hold | `Bias::{Long, Short, StandAside}` — standing aside is a first-class outcome with its own reasons | `playbook::Bias` |
| Strategy reasoning | Every observation that moved the decision, with its signed weight, including the ones that pointed the other way | `TradePlan::observations`, `TradePlan::against` |
| News for the asset | Six public RSS feeds, whole-word matched to the asset's ticker **and** its common name | `market::news` |
| News sentiment / impact score | ✅ **with its measured error rate published beside it** — see §4 | `market::sentiment` |
| History and tracking | Already shipped; now stores the pattern layer and the plan too | `EpochalQuant_Vision/src/history.rs` |
| Educational mode | A glossary that states, for every term: what it is, **how this platform measures it**, **what it is not**, and **how it usually fails** | `trading::education`, `/api/chart-reader/education` |
| English, Spanish, French, Portuguese | Same four, resolved on the device | `EpochalQuant_Vision/src/i18n.rs` |
| Stocks, crypto, forex, commodities, ETFs | The reader is market-agnostic — it measures pixels. The live tools are crypto only, and say so. | — |

### The one that matters

Their pattern detection returns a percentage. Ours returns:

* `fit_error_pct` — the worst anchor's deviation from the ideal shape, **as a
  percentage of the pattern's own height**;
* `symmetry_pct`; `bars_span`; every anchor point;
* `trigger_price`, `invalidation_price`, `measured_target`, `target_reward_risk`;
* `what_would_invalidate`, in words.

All of those are checkable. A confidence percentage is not.

### Detection is affine-invariant, and that is enforced

Every tolerance in `patterns.rs` is a fraction of the series' own high–low
range, never of price. That makes detection identical with and without a price
scale, which is what lets an uncalibrated photo produce real pattern
detections rather than none. The claim is a property test, not a comment:
`patterns_are_affine_invariant` runs the detector on a series and on the same
series pushed through `p → a + b·p` and requires identical structural output.
`the_plan_is_the_same_plan_under_an_affine_map` carries the same guarantee up
into the plan layer.

---

## 3. DCT Alpha — feature by feature

Their published tool list (from `academy.dctalpha.com`), mapped:

### Free tools
| Theirs | Ours | Endpoint |
|---|---|---|
| Market Overview | Trending, three ways | `/api/market/trending` |
| Visual Screener | Order-flow screener | `/api/market/orderflow-screener` |
| Live Liquidations | Recorded liquidations | `/api/market/liquidations/observed` |

### Analysis
| Theirs | Ours | Endpoint |
|---|---|---|
| RSI Heatmap | ✅ | `/api/market/heatmap/rsi` |
| EMA Heatmap | ✅ (distance from EMA) | `/api/market/heatmap/ema` |
| Altcoin Index | ✅ | `/api/market/altcoin-index` |
| Session Analysis | ✅ | `/api/market/sessions` |
| Funding Heatmap | ✅ (annualised) | `/api/market/heatmap/funding` |
| Funding Rate Predictor | ✅ **marked `modelled`** | `/api/market/funding/prediction` |
| Correlation Matrix | ✅ | `/api/market/correlation` |
| Probability Histograms | ✅ (with the Gaussian comparison beside it) | `/api/market/distribution` |
| L/S Ratio Heatmap | ✅ (three populations, not conflated) | `/api/market/heatmap/long-short` |
| Whale vs Retail Delta | ✅ | `/api/market/whale-retail` |

### Liquidation
| Theirs | Ours | Endpoint |
|---|---|---|
| Liquidity Heatmap / Liquidation Heatmap / Liq. Levels | ✅ **`modelled`, with the assumptions published** | `/api/market/liquidations/levels` |
| Liquidation Analytics | ✅ | `/api/market/liquidations/observed` |
| Liq. Velocity | ✅ (per-minute series) | same |
| Liq. Timing | ✅ (hour-of-day profile) | same |
| Cascade Simulator | ✅ **`modelled`** | `/api/market/liquidations/cascade` |
| Flow-Liq Correlation | Partial — the inputs are both served; the joined view is not | — |
| Liquidity Heatmap Pro | Not built (a paid tier of the same model) | — |

### Order flow
| Theirs | Ours | Endpoint |
|---|---|---|
| CVD Chart | ✅ with divergence stated | `/api/market/cvd` |
| Volume Profile (POC/VAH/VAL) | ✅ + low-volume nodes | `/api/market/volume-profile` |
| Trade Footprint | ✅ | `/api/market/footprint` |
| Depth Heatmap / Limit Order Heatmap | ✅ as a **snapshot**, with walls and slippage | `/api/market/depth` |
| Orderflow Screener | ✅ | `/api/market/orderflow-screener` |
| Flow Chart | ✅ (taker flow) | `/api/market/taker-flow` |
| OI Delta Heatmap | ✅ | `/api/market/open-interest`, `/api/market/oi-momentum` |
| Micro Tick Chart | Partial — the tape is fetched; a tick chart is a rendering job | — |
| Slippage | ✅ (book-walk, refuses to price an order the book cannot fill) | `/api/market/depth` |

### Whale and smart money
| Theirs | Ours | Endpoint |
|---|---|---|
| Whale Delta / Whale Radar | ✅ (large prints, threshold from the window's own distribution) | `/api/market/whales/radar` |
| Position X-Ray | ✅ | `/api/market/whales/xray` |
| On-Chain Analytics | ✅ chain TVL + stablecoin supply, via DeFiLlama | `/api/market/onchain` |
| Address-level whale tracking | **Not built.** Needs a labelled address set and an indexer; doing it badly means calling every exchange hot wallet a whale. | — |

### Trading tools
| Theirs | Ours | Endpoint |
|---|---|---|
| Trading Scanner | Already shipped | `/api/setup-scanner/scan`, `/api/scanner/*` |
| Quant Signals | ✅ **each row carries its research status**, and most are `rejected` or `untested` | `/api/market/signals` |
| Smart Alerts | ✅ as definitions with expected firing rate and failure mode | `/api/market/alerts` |
| SL & TP Finder | ✅ | `/api/market/tools/stop-target` |
| Smart Entry Calculator | ✅ + liquidation-price check + fees in R | `/api/market/tools/position-size` |
| Exchange Race | ✅ | `/api/market/tools/exchange-race` |
| Stop Hunt Detector | ✅ **with the base rate**, which is what makes an instance meaningful | `/api/market/tools/stop-hunt` |
| Exchange Lead/Lag | ✅ — and it usually reports "no lead", which is the honest result | `/api/market/tools/lead-lag` |

### AI reports and alerts
| Theirs | Ours | Endpoint |
|---|---|---|
| Daily Brief | ✅ rules-generated, **each line carries its measurement** | `/api/market/reports/daily` |
| Weekly Reports | ✅ | `/api/market/reports/weekly` |
| Market Alerts | ✅ (catalogue) | `/api/market/alerts` |
| Alpha AI Chat | **Not built.** A chat box over market data invents specifics; nothing here does that. | — |

### Chart tools
Roughly 40 overlays. Ours: SMA, EMA, Bollinger, RSI, Stochastic RSI, MACD,
ADX, ATR, volume, volume profile/POC, open interest, funding, OI-weighted
funding, OI change rate, funding velocity, funding predictor, taker buy/sell,
top-trader L/S (accounts and positions), whale-vs-retail delta, bid/ask
imbalance, depth bands, liquidation levels, aggregated liquidations,
liquidation imbalance, fear and greed. Drawing tools and a TradingView-style
canvas are **not** built — the app renders measurements, not a chart surface.

### Community
| Theirs | Ours | Endpoint |
|---|---|---|
| New Listings | ✅ (Binance `onboardDate`) | `/api/market/listings` |
| Liquidation Leaderboard | ✅ | `/api/market/liquidations/leaderboard` |
| OI Momentum | ✅ | `/api/market/oi-momentum` |
| HL Trending | Partial — trending is board-wide, not Hyperliquid-specific | `/api/market/trending` |

### Venue coverage
They advertise 15 exchanges. **We read five** — Binance, Bybit and OKX in full,
Bitget and KuCoin for price and volume — and every response's `coverage` block
names which ones actually answered. A longer list in the marketing copy with a
`coverage` block that quietly says "binance answered" would be worse than a
shorter honest one.

---

## 4. The news tone score (built 2026-08-19)

This was originally left out on the grounds that a keyword lexicon reads
"Bitcoin crashes through resistance" as bearish. It is now built, and the
objection is answered by mechanism rather than waved away.

**Four mechanisms, applied in order** (`market::sentiment`):

1. **Longest phrase first.** `crashes through resistance` is one lexicon entry
   with a positive weight, consumed before `crashes` can match alone.
2. **A directional-context rule.** The *level* a move is aimed at says which
   way price went — "through resistance" is upward, "through support" is
   downward — so the verb's polarity is corrected when the two disagree and
   left alone when they agree. That generalises past the enumerated idioms:
   `plummets through the 4,000 resistance` reads bullish without being listed,
   and `surges through resistance` stays bullish.
3. **Negation** over a four-token window: "SEC denies approval" is not "SEC
   approval".
4. **Hedging** shrinks magnitude without touching the sign, because a reported
   rumour is weaker evidence, not opposite evidence.

**Abstention is a first-class output.** `unclear` is returned when nothing
matched, when the matches cancel, or when the total evidence is thin. It is
rendered as a badge, not as a missing one.

**Every score is auditable.** The terms that fired, their weights, and what
modified each one travel with the score, on the same screen — the same rule as
the trade plan in `trading::playbook`.

**The accuracy is measured and published with every response.** Two labelled
corpora live in the module. `TUNING_SET` is what the lexicon was developed
against; `HOLDOUT_SET` was written before tuning and not consulted while tuning.

| Corpus | Precision when it commits | Coverage | Wrong-direction calls |
|---|---|---|---|
| **Holdout** (published) | **88.0%** | **62.5%** | 3 of 40 |
| Tuning (in-sample, upper bound) | 96.9% | 80% | — |

The gap between the two rows is what fitting a lexicon to its own examples
buys, and it is published for that reason. The shipping floors in
`holdout_accuracy_clears_the_shipping_floor` are set on **precision and
coverage**, not on a single "accuracy" number — that metric conflates
"declined to answer" with "answered wrongly" and would push a maintainer to
make the classifier guess more.

Roughly one confident call in eight points the wrong way, and the product says
so in that many words — generated from the measurement rather than typed, so
the sentence cannot drift from the number.

The holdout was measured twice. The second measurement followed a correction to
`implied_direction` found by reading the code, not by inspecting holdout errors:
the first version inverted *every* directional verb aimed at a ceiling, so
"surges through resistance" scored bearish — the mirror image of the failure the
rule exists to prevent. That is recorded rather than folded into one number,
because a holdout re-measured after a change is slightly weaker evidence than
one measured once.

## 5. What was deliberately not built

Each of these is a decision, not a backlog item.

**No AI chat over market data.** A chat interface asked "will BTC go up" will
answer, and the answer will be fluent. `/api/market/signals` exists instead: the
same readings, with what the research actually found about each one.

**No "impact" score on a headline.** Tone is the wording; impact would be a
claim about the market's reaction, which needs an event study this platform has
not run.

**No address-level whale tracking.** See above.

**No drawing tools.** Vision is a measurement tool, not a charting package.

**No "liquidation heatmap" rendered as data.** It is rendered as a model, with
`LEVERAGE_PROFILE` and `MAINTENANCE_MARGIN_RATE` published in the response and
a `not_measured` list naming five things the model cannot know. This is the
single biggest honesty difference in the whole document: **no venue publishes
where positions liquidate**, and every terminal that draws one in the same
style as the order book is making a claim it cannot support.

---

## 6. The three rules the new code is built around

1. **Provenance travels with the number.** `market::Provenance` is
   `Observed | Derived | Modelled`, and `Measure::modelled` will not construct
   without an `assumption` string.
2. **Coverage is reported, never faked.** Every response carries
   `market::Coverage`: which venues answered, which did not and why, which
   symbols had no data, whether the window was truncated. A shorter list is
   never returned silently.
3. **Caveats are data, not documentation.** Every tool returns the specific
   thing a reader of *that* tool gets wrong, in the response body. A caveat
   that lives only in a doc is a caveat nobody sees.

---

## 7. Bugs found and fixed on the way

* **The tone classifier's directional rule inverted the wrong half.** It
  negated *every* directional verb aimed at a ceiling, so "surges through
  resistance" scored bearish — the mirror image of the failure the rule exists
  to prevent. Found by reading the code, not by inspecting holdout errors;
  `implied_direction` now takes the direction from the level noun and only
  corrects the verb when the two disagree.
* **`build_entry_and_stop` priced an at-market entry at a stale trigger.** A
  market that had run 8 points past a level produced a plan whose
  reward-to-risk was computed from a fill nobody could get. `EntryPlan` now
  carries `reference_price` separately from `trigger_price`, and every risk
  figure uses the former.
* **The plan's stop came from the window's lowest bar.** In a staircase trend
  that is several legs back, which turned a 2:1 structure into a 0.5:1 one.
  Stops now anchor to the most recent confirmed swing beyond the entry.
* **Patterns did not declare what their trigger meant.** A rising channel's
  trigger is a level to *buy back at*; reading it as a breakout reported a
  completed entry that never happened. `ChartPattern::entry_style` now says
  which.
* **`TierLimits::apply_enterprise_overrides` did not cover `chart_reader`.** An
  Enterprise tenant whose contract raised every other limit silently kept the
  default 999 999 — harmless in that direction, but the same omission for a
  lowered limit would have been a billing bug. Both it and the new
  `market_analytics` are now covered.
* **Three dashboard panels would have looped on a failed first fetch.**
  `use_effect` re-runs whenever a signal it read changes, and a failure sets the
  error signal — so the error path re-fired the request for as long as the panel
  stayed open. Each now guards with a flag set *before* the request. The same
  bug was present and fixed in the mobile app.
* **Liquidation side-mapping existed in two places.** `market::collector` is now
  the single definition of "a `SELL` force-order is a liquidated long", and
  `api::market_intelligence` delegates to it. Inverting that mapping produces
  charts that look correct and mean the opposite.

---

## 8. Where a user reaches all of this

| Surface | Route |
|---|---|
| Web dashboard | Dashboard → **Markets** workspace tab |
| Web, direct link | `/{lang}/markets`, and a **Markets** entry in the navbar |
| Mobile app | Markets, News, Learn tabs |
| API | `/api/market/*`, `/api/chart-reader/*` |

The web workspace has five sub-panels — Market tools, Chart reader, News and
tone, Position sizing, Glossary — and the standalone page renders the same
component rather than a second implementation of it.

The tool menu is built from `GET /api/market/capabilities` rather than
hard-coded, in both clients. A tool added server-side appears without a
frontend deploy or a new APK, and a tool removed there stops being a dead
button. Both clients still validate every path they are handed
(`is_local_api_path`): a path that arrived over the network is not a path the
client chose, and following an absolute URL would aim an authenticated request
at another host.

## 9. Deployment checklist

1. `market_analytics` is a **metered action**. It is present in the
   `TierLimits` struct, in all seven tier literals, in `get_limit`, and in the
   enterprise overrides. Removing any one of those makes every `/api/market/*`
   endpoint return "rate limit exceeded" to every tier — a limit of 0 means
   *denied*, not unlimited.
2. Nothing new needs an API key. Every upstream is a public, unauthenticated
   endpoint.
3. `MARKET_INTELLIGENCE_DATA_DIR` (or `EPOCHALQUANT_MARKET_DATA_DIR`) must
   point at the collector's output for the **observed** liquidation endpoints.
   Without it they correctly report `no_data` rather than zero activity.
4. `bin/live_collector` must be running for observed liquidations to have any
   coverage at all. Liquidation history cannot be backfilled.
5. The public venue endpoints are IP rate-limited per deployment.
   `market::cache` is what keeps a 200-symbol heatmap from being 200 requests
   per viewer; its TTLs are per endpoint class and should not be raised without
   thinking about what each one is caching.
6. The tone classifier needs no model file and no configuration: its lexicon
   and both labelled corpora are compiled into the binary, and its published
   accuracy is computed at request time from `HOLDOUT_SET`. There is nothing to
   deploy alongside it and nothing that can be missing in production.
7. The user-facing accuracy sentences are **generated** from the measurement
   (`news::news_caveat`, the `caveat` on `/api/market/news/tone`). Do not
   replace them with typed prose: a restated figure drifts from the real one
   the first time the classifier changes, and this feature's entire defence is
   that its numbers do not drift.
8. Rebuild the APKs (`scripts/build_android_apks.sh vision`) and redeploy the
   frontend image so `/static/downloads/` serves them. The mobile app is **not**
   built by `publish_images.sh`.
9. **`git push` alone does not update production** — see
   `scripts/publish_images.sh`.
