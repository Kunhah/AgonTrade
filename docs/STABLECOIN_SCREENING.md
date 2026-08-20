# Stablecoin discount screening

The arbitrage service includes a read-only stablecoin discovery funnel. It
cannot place an order. A separately configured taker profile may opt into the
`stablecoin_repeg_enabled` execution strategy.

Before entry, the repeg path requires a persistent venue-local discount,
fee-adjusted edge, acceptable spread, a verified L2 wall pair, and a healthy
cross-venue consensus. Configure
`stablecoin_min_consensus_venues` (default `3`) and
`stablecoin_max_consensus_deviation_bps` (default `100`). Consensus is a health
gate; the exit is placed before live sell resistance. Stop-loss and maximum-age
backstops still bound a failed recovery.

Open inventory is journaled per profile in Redis and restored only after live
balance reconciliation. Enable Redis persistence in production. Scanner rows
are deliberately not auto-promoted to live trading because credentials,
issuer/custody approval, and transfer-network compatibility cannot be inferred
from public market data.

## Same-exchange stablecoin grid

The repeg path is now a fee-aware support grid. The scanner requires:

- 365 usable daily candles;
- at least 25 bps average daily range;
- range that still clears the market's own round-trip cost — maker entry fee
  plus taker exit fee plus safety margin — by a configurable margin, because a
  pair that moves less than it costs to trade is not tradeable;
- two repeated supports, drawn from a trailing window (90 days by default) so
  last year's price regime cannot suggest today's bid levels;
- no close outside `0.99-1.01` for more than five consecutive days **anywhere
  in the audited window**, not merely in the run still open on the last bar. A
  pair that recovered from a three-week depeg still failed the peg discipline
  test, and the audit reports both numbers.

Live execution requires healthy multi-venue consensus and a fresh L2 book,
posts one tick ahead of a large buy wall, and targets one tick before a large
sell wall.

Capital is divided equally across a frontend-selectable 2-4 levels. Each level
steps down to the next qualifying wall below the ones already holding
inventory, so the buckets occupy distinct supports instead of stacking on the
best one; with no further wall available, no order is placed. Wall multiple,
minimum wall notional, and resting-order TTL are also persisted from the
frontend. The edge must cover actual maker+taker fees, safety margin, and
slippage; no exchange is assumed fee-free. Partial fills enter the durable held
journal with its caps, depth-checked exit, stop, and maximum holding time.

Historical qualification reduces bad candidates but cannot prove issuer
solvency or recovery. Manually configured pairs still require due diligence.

### Maker exit (opt-in)

The grid always *enters* passively — a post-only bid one tick in front of the
buy wall — but by default it exits by taking the bid once the bid reaches the
target, so a round trip costs maker + taker. `stablecoin_maker_exit` rests the
sell one tick before the resistance wall instead, so both legs pay the maker
rate. On a zero-maker venue that is the difference between a 15 bps and a 5 bps
round trip, which decides whether a low-range pair clears
`STABLECOIN_GRID_MIN_NET_DAILY_RANGE_BPS` at all.

What it costs is fill certainty: a resting sell only executes if the market
comes to it. It is bounded by `stablecoin_maker_exit_max_age_secs` (default
900, counted from when the position was opened), after which the position takes
the bid; the stop-loss and max-hold backstops cancel the order and force the
exit regardless. If the venue rejects the post-only price because it would
cross, the bid is already at the target and the exit is taken immediately.

Only stablecoin-grid inventory is affected. The order is journaled: inventory
backing a resting order is locked rather than free, so a restart adopts the
working order instead of failing that row's balance reconciliation and leaving
the sell unattended.

### Fees

Zero-fee stablecoin promotions are granted per market, never venue-wide, and
they are the reason a pair that moves only 30 bps a day can pay at all. Fees
resolve most specific first: an operator override for the exact market, then a
rate the venue publishes per symbol (MEXC, KuCoin and CoinEx do), then a venue-wide
override, then a conservative retail default. Maker and taker are tracked
separately because the grid posts its entry and takes its exit.

The entry gate prices the trade the same way. A grid entry is *always* a
post-only resting bid, so it is charged the maker rate and no entry slippage —
a resting order fills at its limit price or not at all. Only the exit is
charged taker (the maker exit can always fall back to taking the bid) and only
the exit carries a slippage cushion. Charging two taker legs to a strategy
whose entry is passive overstates its cost by the full taker rate, which on a
10 bps venue is more than the entire edge of a typical peg dip and makes the
gate unsatisfiable — the bot then places no orders at all, indefinitely, with
nothing to show for it. Volatile delayed entries do cross on entry and keep
both taker legs.

Seeding a profile from a scanner row copies that row's resolved maker and taker
fees onto the detected venue. Left on a flat default, a pair with a zero-fee
promotion is priced 10-20 bps above what it actually costs to trade, and the
strategy the promotion exists to enable can never clear its own gate.

### Why a grid reports "no trades"

The grid runs both legs on one venue. The cross-venue near-miss scan skips any
pair whose legs share an exchange, so a grid that never fires used to produce
no trades, no near-misses and no reason — leaving "the market never dipped"
indistinguishable from "this configuration is arithmetically impossible".

A blocked grid now records its own near-miss, throttled per symbol like the
cross-venue one, with both legs naming the same venue. It carries the discount
the market actually offered, the fees charged, how far short of the bar it fell,
and which gate stopped it: peg-health consensus (the most common — a pair
listing on one venue against the default requirement of three), the entry band,
local spread, the fee/min-edge bar, the learned path gate, an unfinished
persistence streak, or size. When a grid is quiet, that row is the answer.

Two structural silences were removed alongside it. A maker-style profile used
to route *exclusively* through maker-then-hedge, so enabling the grid on one
produced a bot that could never run it — and because the maker near-miss scan
also enumerates venue pairs, no near-miss either. The grid is itself a maker
strategy (post-only entry, optional resting exit), so it now dispatches from
the maker branch too, and the form no longer silently clears the flag when the
style is maker. Separately, *every* near-miss scan skips same-exchange pairs,
so a symbol live on a single venue produced no row of any kind — a running bot
was indistinguishable from a dead one. When no strategy can construct even a
near-miss, a book-state row is recorded instead, naming what the book actually
looks like (one venue quoting, peers stale or frozen, or quotes outside the
freshness budget). It carries no prices, so it has its own slower budget and
never displaces a row that has real numbers in it.

### Freshness on a pegged book

A stablecoin at 1.0000 with a deep book holds the same top-of-book for minutes.
The cross-venue paths treat a price unchanged for more than a few seconds as a
dead feed, because that is the classic source of a phantom persistent gap: one
venue's stale quote measured against another's live one. Applied to the grid
that rule inverts — the grid has no second venue to be fooled by, and a sticky
tight book is the exact condition it exists to trade, so it was rejecting every
tick of its own premise (`entry venue quote is stale or untradeable`, forever).

The grid is therefore held to the same-venue liveness rule instead: the quote's
own age against `max_quote_age`, which advances on every poll whether or not
the price moved and is what actually separates a live quote from a dead one.
The off-peg sanity check still applies — a stablecoin quoted at 9.49 is bad
data on any path — and the cross-venue paths keep the price-frozen rule intact.

Fees are resolved before any gate runs, so a rejection that never reached a
price still reports what the pair costs to trade. Previously those rows showed
`0 + 0 bps`, which on a dashboard built for fee-sensitive spreads reads as a
zero-fee venue rather than "not measured".

### Watching the peg

Every minute, a running bot records one line per stablecoin market it saw:

```
peg USDM/USDT on mexc: now -1.20 bps from par, deepest dip 3.40 bps below par,
best bid 0.80 bps above par (last minute)
```

The deepest dip is the number that matters and the report is sorted by it. The
grid only buys below par, and a dip that lasted a single tick is still a
tradeable dip — reporting only where the price sat when the window closed would
hide exactly the event the strategy exists to catch. The premium is the exit
side of the same round trip: it says whether a filled level could have unwound.

Compare the deepest dip against the bot's entry bar, which is
`min_edge_bps + maker fee + taker fee + one slippage cushion`. If the deepest
dip over a day never approaches it, the pair cannot pay at these fees and no
amount of tuning the other gates will change that.

A large dip is not automatically an opportunity. A market that is simply
*priced* at a discount reports the same dip number as one that fell and
recovered, and it is the more attractive-looking of the two. The report
separates them:

```
peg USDF/USDT on mexc: now -39.50 bps from par, deepest dip 40.00 bps below par,
best bid 0.00 bps above par (last minute) - PARKED, not oscillating: closest
approach to par all window was 39.00 bps, so this is the market's price, not a
dip. A grid entering here buys and holds rather than round-trips
```

This fires when a market got at least 5 bps below par and never retraced even
half of it. The strategy's whole premise is reversion to 1.00; an asset trading
at a persistent discount is not obliged to return there, so buying it is not
buying a dip - it is acquiring a depreciated asset. Check for this warning
before loosening any gate that is blocking entry, because the gate may be the
only thing preventing an unrecoverable position.

A configured market that receives no quotes at all gets its own warning:

```
no quotes at all for USDX/USDT in the last minute - these markets produce no
trades and no near-misses because nothing is arriving to evaluate
```

This is the distinction an empty dashboard cannot make on its own. Trades,
near-misses and peg lines are all emitted downstream of an arriving quote, so a
market whose feed is silent looks exactly like one that is being evaluated every
tick and simply never qualifies. When this warning appears, the problem is
upstream of the strategy: the pair is not listed on the selected venue, or is
spelled differently there. Both reports are capped at six lines per minute so a
bot watching many markets cannot evict its own errors from the activity log.

### Paper-test presets

The arbitrage form now includes Conservative, Balanced and Exploratory grid
paper presets. They force paper mode and configure the grid, consensus and risk
controls together while preserving the currently selected pair, venues, fees
and notional. Save each arm as a separate profile and compare realized net P&L,
drawdown, fill rate, median/p95 holding time, capital utilization, forced exits
and positions that never reached their target.

It identifies USD-pegged assets with DefiLlama's catalog — plus fiat `USD` and
Kraken's `ZUSD`, so venues quoting stablecoins against a dollar balance rather
than against USDT are screened at all — and joins them to public spot books on
Binance, Bybit, MEXC, OKX, Gate, KuCoin, Kraken and CoinEx. Narrow that list
with `STABLECOIN_SCREENER_VENUES`. CoinEx needs both of its API versions: v2
carries the market catalog and fee rates, v1 is the bulk ticker that carries an
executable book; a last-trade price is never accepted as a price you could have
bought at.

The hard discovery gates are identity, history and cost. Thin depth, low
volume, a wide spread and a small current discount are reported as risk flags
instead: the method deliberately hunts obscure pairs, and it is the executor
that refuses an entry against a live book. Ticker-symbol collisions are
rejected outright.

Use the authenticated endpoint:

```text
GET /api/v1/stablecoin-screen
```

Or run a one-off, credential-free screen:

```bash
cd EpochalQuant_Arbitrage
ARB_RUN_MODE=screen-stablecoins cargo run --quiet
```

The response is a funnel:

- `candidates`: identity-safe markets that passed the history, cost, support
  and peg audits. A candidate need not be discounted at the instant of the scan.
- `rejected_preview`: rows that failed, with exact `rejection_reasons`.
- `rejection_summary`: counts of reasons across the stablecoin universe.

Each cycle downloads history for a bounded number of markets. Candles are
cached across cycles and the budget is spent only on markets not already
cached, so coverage of the universe accumulates instead of re-reading the same
top-ranked rows forever. Until a market has been audited it reports
`history_not_enriched_within_cycle_limit` and stays out of `candidates` —
unaudited is not the same as qualified.

Relevant optional environment variables:

```text
STABLECOIN_SCREENER_ENABLED=false  # opt in only when the dashboard needs it
STABLECOIN_SCREENER_INTERVAL_SECS=300
STABLECOIN_SCREENER_VENUES=binance,bybit,mexc,okx,gate,kucoin,kraken,coinex
STABLECOIN_SCREENER_INCLUDE_FIAT_USD=true
STABLECOIN_SCREENER_MIN_DISCOUNT_BPS=25
STABLECOIN_SCREENER_MIN_TOP_NOTIONAL_USD=250
STABLECOIN_SCREENER_MIN_VOLUME_24H_USD=100000
STABLECOIN_SCREENER_TAKER_FEE_BPS={"binance":10,"bybit":10,"mexc":5,"okx":10,"gate":20}
STABLECOIN_SCREENER_MAKER_FEE_BPS={"mexc":0}
STABLECOIN_SCREENER_PAIR_TAKER_FEE_BPS={"bybit:PYUSDUSDT":0}
STABLECOIN_SCREENER_PAIR_MAKER_FEE_BPS={"bybit:PYUSDUSDT":0}

STABLECOIN_GRID_MIN_HISTORY_DAYS=365
STABLECOIN_GRID_MIN_DAILY_RANGE_BPS=25
STABLECOIN_GRID_MIN_NET_DAILY_RANGE_BPS=10
STABLECOIN_GRID_SAFETY_MARGIN_BPS=5
STABLECOIN_GRID_MAX_PEG_BREACH_DAYS=5
STABLECOIN_GRID_MIN_SUPPORT_LEVELS=2
STABLECOIN_GRID_SUPPORT_LOOKBACK_DAYS=90
STABLECOIN_GRID_SUPPORT_TOLERANCE_BPS=10
STABLECOIN_GRID_HISTORY_ENRICHMENT_LIMIT=25
STABLECOIN_GRID_HISTORY_CACHE_SECS=43200
```

Pair fee keys are `venue:SYMBOL` in the venue's own symbol spelling, matched
case-insensitively, and win over every other source — put the account's real
rate there.

The engine recognises a pair as stablecoin/stablecoin from a built-in list of
USD-pegged tickers; `ARB_EXTRA_STABLE_SYMBOLS=USDQ,USDW` adds listings that
appear between releases. Anything named there is treated as pegged to one
dollar, which changes tick/lot defaults and unlocks the grid strategy, so a
wrong entry is not free. Yield-bearing wrappers (sUSDe, sUSDS, sDAI, USDY) and
non-dollar pegs are deliberately excluded: they are designed to drift away from
1.00, and buying their "discount" back to par is exactly the wrong trade.

This is a discovery filter, not a trade recommendation. Redemption access,
issuer/reserve risk, exchange deposit/withdrawal availability, and historical
recovery behaviour remain separate due-diligence gates.
