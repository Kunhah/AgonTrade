# Market analytics (`src/market/`)

Status: **implemented, undeployed**
Date: 2026-08-19
Scope: `EpochalQuant_Bot/src/market/**`, `EpochalQuant_Bot/src/api/alpha.rs`,
`EpochalQuant_Vision` markets screens.

---

## 1. What it is

Forty-plus read-only analytics tools over public venue data: heatmaps, funding
and open interest, order flow, liquidation modelling, positioning, cross-venue
comparison, briefings and headlines. It is the surface the crypto analytics
terminals sell, built to this platform's rules rather than theirs.

Nothing in this module places an order, signs a request, or reads a credential.
Every upstream is a public unauthenticated endpoint. That is why it is a
separate tree from `brokers::`, which models an account and whose `Broker`
trait is shaped around settling orders.

## 2. The three rules

**1. Provenance travels with the number.**

```rust
pub enum Provenance { Observed, Derived, Modelled }
```

* `Observed` — the venue reported this.
* `Derived` — arithmetic on observed values, no extra assumption.
* `Modelled` — an assumption the market does not publish was required.

`Measure::modelled` cannot be constructed without an `assumption` string. The
API's capability catalogue tags every tool with its provenance, and the mobile
client renders a modelled result behind a banner rather than beside an observed
one.

**2. Coverage is reported, never faked.** Every response carries a `Coverage`:
which venues answered, which did not and why, which symbols had no data,
whether the window was truncated. A shorter list is never returned silently,
and a failed cell in a heatmap says *why* rather than being absent — an absent
cell reads as "nothing interesting here".

**3. Caveats are data.** Every tool returns the specific thing a reader of that
tool gets wrong, in the response body. A caveat that lives only in a doc is a
caveat nobody sees.

## 3. Module map

| Module | Holds |
|---|---|
| `sources` | Read-only clients for five venues: klines, tickers, open interest, funding, long/short ratios, taker flow, depth, trades |
| `cache` | TTL cache in front of every upstream call, with per-endpoint-class TTLs |
| `collector` | Reader for this deployment's own recorded liquidation and open-interest CSVs |
| `heatmaps` | RSI, EMA, funding, funding z-score, long/short, whale-vs-retail, correlation, altcoin index, sessions, return distribution |
| `derivatives` | Open interest and OI delta, funding history and projection, cross-venue funding, taker flow |
| `orderflow` | CVD, volume profile, footprint, depth/walls/slippage, order-flow screener |
| `liquidations` | The liquidation model, the cascade simulator, recorded liquidations, the leaderboard |
| `whales` | Large prints, position x-ray, on-chain aggregates |
| `tools` | Stop/target finder, position sizing, stop-hunt detector, exchange race, lead/lag, quant signals |
| `reports` | Daily and weekly briefs, alert definitions |
| `community` | New listings, trending, OI momentum |
| `fear_greed` | A published-weights sentiment index, plus the third-party one for comparison |
| `news` | Six public RSS feeds with whole-word relevance matching, each headline tone-scored |
| `sentiment` | The tone classifier, its lexicon, and the two labelled corpora its accuracy is measured on |

## 4. Venues

Five, not fifteen: **Binance, Bybit and OKX** serve every endpoint used here;
**Bitget and KuCoin** are read for price and volume only. A tool that needs
funding, open interest or depth **rejects** a price-only venue with a message
naming the ones that work, rather than returning an empty result that reads as
"no funding".

Symbol and interval spelling is translated per venue in `Venue::symbol_for` and
`Interval::interval_for`, each with a test per venue. Bybit and OKX return
klines newest-first; `parse_bybit_klines` and `parse_okx_klines` reverse them,
and `newest_first_venues_are_reversed_into_chronological_order` holds them to
it — every indicator, pattern and CVD downstream assumes chronological order,
and a reversed series produces plausible numbers that are all backwards.

Bybit and OKX report the **taker** side on their trade feeds, which is the
inverse of Binance's `buyer_is_maker`. Getting that backwards inverts every
order-flow reading; the mapping is in one place per venue with a comment
saying so.

## 5. The liquidation model — read this before rendering it

**No venue publishes where positions will be liquidated.** The heatmap every
terminal sells is a model: an assumed leverage distribution applied to reported
open interest, with assumed entry prices.

Ours is the same model, with the assumptions **in the response**:

* `LEVERAGE_PROFILE` — six buckets and their weights, a public constant so a
  reader can disagree with it concretely.
* `MAINTENANCE_MARGIN_RATE` — one rate, where real schedules are tiered.
* Entry prices proxied by the traded volume profile of the window, which is a
  much better assumption than "uniform" and still a proxy.
* A `not_measured` list naming five things the model cannot know, including
  cross-margin positions and positions on other venues, which is most of them.

`observed_liquidations` is the honest counterpart: force-orders this
deployment's collector actually recorded, with coverage that begins when the
collector started. Liquidation history **cannot be backfilled** — the data does
not exist to buy — so a symbol with no file reports `no_data`, which is not the
same as "no liquidations happened". Binance also throttles its force-order feed
to one message per second per symbol, so a recorded cascade total is a floor.

## 6. Quant signals

`/api/market/signals` is deliberately the opposite of a signals tab. Each row
carries the research status this platform's own testing produced:

| Status | Meaning |
|---|---|
| `validated` | A walk-forward result exists. Currently one row: the funding z-score, from the pooled BTC/ETH short-side fade that cleared 10 bps at t = 3.36. |
| `rejected` | Searched and failed. Price-indicator families (RSI, MACD, Bollinger) — none survived rolling multi-fold walk-forward. |
| `descriptive` | No directional claim to validate (ADX, ATR, volume ratio). |
| `untested` | No result exists on this platform. |

Most rows are not `validated`. A list where everything is a signal is a list
where nothing has been tested.

## 7. Rate limits and caching

Public venue endpoints are IP rate-limited **per deployment**, not per user, so
an uncached 200-symbol heatmap is 200 requests per viewer and three viewers is
a ban. `market::cache` sits in front of every upstream call with TTLs chosen
per endpoint class by how fast the underlying value moves — five seconds for a
book snapshot, thirty minutes for a symbol list. Fan-out is bounded to eight
concurrent upstream requests per screen.

The API meter is a single action, `market_analytics`, for the whole surface:
the cost driver is the fan-out, and separate meters would let a user spend a
cheap allowance on the expensive call.

## 8. Endpoints

All under `/api/market/`, all JWT-authenticated, all metered on
`market_analytics` except `capabilities` and `alerts`.

```
capabilities                     the self-describing tool catalogue
heatmap/rsi | ema | funding | funding-zscore | long-short
whale-retail | correlation | altcoin-index | sessions | distribution
open-interest | funding | funding/prediction | funding/venues | taker-flow
cvd | volume-profile | footprint | depth | orderflow-screener
liquidations/levels | cascade | observed | leaderboard
whales/radar | whales/xray | onchain
sentiment | news | listings | trending | oi-momentum
tools/stop-target | tools/position-size (POST) | tools/stop-hunt
tools/exchange-race | tools/lead-lag | signals
reports/daily | reports/weekly | alerts
```

`tools/position-size` is a POST because its body carries account equity, which
has no business in a URL, a proxy log or a browser history.

`capabilities` is the contract with the mobile client: the app builds its
navigation from it, so a tool added here appears in the app without shipping a
new APK, and a tool removed here stops being a dead menu entry. The client
still validates every path it is handed (`market::is_local_api_path`) — a path
that arrived over the network is not a path the app chose, and following an
absolute URL would send the bearer token to another host.

## 8a. The news tone score

A financial-domain lexicon with phrase-first matching, a directional-context
rule, negation, hedging and abstention. Full rationale in the module docs; the
short version is that the four mechanisms exist so "Bitcoin crashes through
resistance" scores bullish while "Bitcoin crashes to a six-month low" scores
bearish.

Its accuracy is **measured on a holdout corpus written before the lexicon was
tuned**, and both that figure and the in-sample one travel with every
`/api/market/news` response and are rendered on the screen that shows the
badges:

| | Precision when it commits | Coverage | Wrong-direction calls |
|---|---|---|---|
| Holdout | 88.0% | 62.5% | 3 of 40 |
| In-sample | 96.9% | 80% | — |

**Do not tune against `HOLDOUT_SET`.** The moment it is used to adjust a weight
it stops being a holdout and the number it produces stops being evidence. If
the classifier needs improving, extend `TUNING_SET` and the lexicon, then
measure the holdout once.

`POST /api/market/news/tone` scores arbitrary headlines, and the dashboard
exposes it as a box a user can type into. That is deliberate: a classifier
nobody can poke at is one they have to take on trust, and the fastest way to
learn where this one fails is to try to break it.

## 9. What is not built, and why

* **Address-level whale tracking.** Needs a labelled address set and an
  indexer. Done badly it calls every exchange hot wallet a whale.
* **A chat interface over market data.** It would answer "will BTC go up", and
  the answer would be fluent. `/api/market/signals` exists instead.
* **An "impact" score on a headline.** Tone is a fact about the wording. Impact
  would be a claim about the market's reaction, which needs an event study this
  platform has not run.
* **A continuous order-book feed.** The collectors (`bin/l2_collector`,
  `bin/bybit_l2_collector`) write to the research host's disk, not to a service
  this API can query. Depth tools are therefore snapshots, and say so — a
  snapshot can show resting size, and cannot show size being pulled, which is
  what those heatmaps are usually read for.
