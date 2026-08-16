# Volatile cross-exchange screening

The arbitrage service includes a read-only volatile spot scanner. Unlike the
stablecoin screen, it does not compare an asset with a peg. It builds an
explicit two-leg route for the same base/quote market:

1. buy the base at venue A's executable ask;
2. sell the base at venue B's executable bid;
3. subtract both taker fees and a slippage buffer;
4. reject the route unless both legs pass spread, top-book depth, and 24-hour
   volume gates.

Stablecoin bases are excluded from this scanner. Venue A and venue B must be
different. Very large gaps are also rejected because they are more likely to
be stale quotes, suspended markets, or reused ticker symbols than executable
arbitrage.

Use the authenticated endpoint:

```text
GET /api/v1/volatile-screen
```

Or run one credential-free snapshot:

```bash
cd EpochalQuant_Arbitrage
ARB_RUN_MODE=screen-volatile cargo run --quiet
```

The response separates `candidates` that passed every market-data gate from
`rejected_preview`, and aggregates all failures in `rejection_summary`.

Relevant optional environment variables:

```text
VOLATILE_SCREENER_ENABLED=true
VOLATILE_SCREENER_INTERVAL_SECS=30
VOLATILE_SCREENER_MIN_NET_EDGE_BPS=15
VOLATILE_SCREENER_MAX_GROSS_EDGE_BPS=500
VOLATILE_SCREENER_MIN_TOP_NOTIONAL_USD=250
VOLATILE_SCREENER_MIN_VOLUME_24H_USD=100000
VOLATILE_SCREENER_MAX_LOCAL_SPREAD_BPS=30
VOLATILE_SCREENER_REQUIRE_VERIFIED_DEPTH=true
VOLATILE_SCREENER_REQUIRE_VERIFIED_VOLUME=true
VOLATILE_SCREENER_SLIPPAGE_BUFFER_BPS=10
VOLATILE_SCREENER_QUOTE_ASSETS=USDT,USDC,FDUSD,DAI,USD
VOLATILE_SCREENER_TAKER_FEE_BPS={"binance":10,"bybit":10,"mexc":5,"okx":8,"gate":20}
```

Qualified means market-data-qualified, not immediately tradable. The route
assumes the volatile asset is already funded on the sell venue so both legs can
execute together. Deposit/withdrawal status, shared blockchain networks,
balances, account-specific fee tiers, order-size rules, quote timestamps, and
post-trade rebalancing still need verification before execution is enabled.

## Trading modes

The configured live/paper strategy supports two distinct paths:

- **Immediate arbitrage (`Taker`)** sends the buy and sell IOC concurrently.
  Before either order is sent, the executor re-checks both books and verifies
  quote funds on the buy venue plus pre-funded base inventory on the sell
  venue. It never assumes an inter-exchange transfer can complete in time.
- **Buy now / sell later (`BuyAndHold`)** is an explicit, directional opt-in.
  It only runs when no immediate arbitrage clears. Entry requires at least
  three fresh spot venues, a persistent venue-local discount, acceptable local
  spread, positive expected edge after both future fees and both slippage
  cushions, sufficient ask depth, and venue order filters.

Delayed positions use the existing held-position manager. It sells on the same
venue when the bid reaches fee-adjusted breakeven plus
`breakeven_safety_bps`, or force-exits at `hold_stop_loss_bps` or
`max_hold_secs`. `max_held_positions` prevents accumulation. These three
backstops and auto-resell must all be enabled; unsafe/unbounded profile payloads
are rejected.

The dashboard exposes the delayed strategy under **Risk & holds** for taker
profiles. It is disabled by default. Its profile fields are:

```text
delayed_exit_enabled=false
delayed_min_entry_discount_bps=40
delayed_max_entry_discount_bps=150
delayed_persistence_ticks=3
delayed_max_local_spread_bps=25
```

The **Scoring** controls apply to both immediate arbitrage routes and delayed
same-venue routes. After warmup, routes with poor recent fill/success rates or
insufficient realized expected edge stop receiving new entries. Immediate
arbitrage also uses bounded performance-based sizing; delayed entries retain
the fixed base size because they carry directional risk. Evidence ages so a
route can be tested again after the market regime changes.

Paper mode and the replay backtester both retain the position between entry and
exit. Profit is recorded only when the later sell actually fills; positions
still open at the end of a replay are force-valued against the final book.
