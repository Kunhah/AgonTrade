# Crypto Research Handoff — Claude Code Review

Status: **research only; no newly proposed strategy is approved for deployment.**

This document records the recent crypto-strategy research, the data-collection
state, and the review criteria. It is intended to let another agent reproduce
the conclusions without relying on chat history.

## 1. Scope and non-negotiable research rules

- Do not call an in-sample result a strategy.
- Use chronological, untouched holdouts. Do not randomly shuffle market data.
- Decisions must use only data known before the bar/trade being evaluated.
- Include plausible execution costs. A gross signal that cannot clear costs is
  not deployable.
- A source that is configured but has not demonstrably written advancing files
  is **not collected data**.
- Collection services are read-only. None of the collectors place orders.

## 2. Previous conclusions

### Rejected or non-deployable

| Family | Conclusion | Why |
|---|---|---|
| Funding fade / OFI | Reject | Earlier encouraging output did not survive correct continuous out-of-sample validation. The legacy fold method was not trustworthy; the post-April pooled result was weak and BTC was negative. |
| Cash-and-carry funding yield | Not directional alpha | It models yield, but basis, execution, venue, and liquidation risks remain. |
| Options short-vol / VRP variants | Reject / insufficient evidence | No robust out-of-sample result at realistic costs. |
| Cross-sectional momentum | Reject | Failed prior robustness checks. |
| Price-only BTC–ETH beta-hedged spread reversion | Reject | The selected configuration had +30.9% / Sharpe 1.03 in train, but -17.5% / Sharpe -0.83 in the untouched test. |
| BTC-beta-neutral alt residual momentum | Reject | +13.0% / Sharpe 0.80 in train, but -17.0% / Sharpe -1.23 in the untouched test. |
| Long-only volume-confirmed breakouts | Not deployable | Positive holdout return (+23.8%) but Sharpe 0.58 and 31.2% max drawdown. It is only a possible regime-filter research lead. |

The daily price-only tests are reproducible with:

```sh
cd EpochalQuant_Bot
python3 scripts/price_relative_value_test.py
```

Source: `EpochalQuant_Bot/scripts/price_relative_value_test.py`.

### Defensive overlay, not alpha

The MA200-style risk shield was assessed as a defensive exposure overlay, not a
standalone source of return. It may reduce risk for a holder but does not meet
the standard for a new trading strategy.

## 3. Collection state and data contracts

### Existing OI/liquidation collector

Source: `EpochalQuant_Bot/src/bin/live_collector.rs`.

- Binance open interest: BTCUSDT and ETHUSDT, configured at five-minute
  attempts with retries.
- Binance liquidation stream: writes individual liquidation prints.
- The VPS previously showed intermittent Binance connectivity. A successful
  `openInterest` HTTP response does not prove that the collector is writing
  continuously; timestamps/files must be checked after deploy.
- The collector now reports repeated zero-frame liquidation delivery instead of
  silently treating a header-only file as collected data.

### L2 trades and order book

Source: `EpochalQuant_Bot/src/bin/l2_collector.rs`.

Configured symbols: BTCUSDT, ETHUSDT, SOLUSDT.

Raw inputs:

```text
{data_dir}/{SYMBOL}/trades/{SYMBOL}-aggtrade-YYYY-MM-DD.csv
  ts,price,qty,is_buyer_maker

{data_dir}/{SYMBOL}/orderbook/{SYMBOL}-bookticker-YYYY-MM-DD.csv
  ts,bid,bid_qty,ask,ask_qty
```

The book is sampled every 100 ms. A janitor processes completed days, creates
per-minute permanent features, gzips raw files, and expires compressed raw data
after 30 days:

```text
{data_dir}/{SYMBOL}/microstructure/{SYMBOL}-l2feat-YYYY-MM-DD.csv
  minute_ms,mid,spread_bps,top_imbalance,bt_count,trades,buy_vol,sell_vol,ofi,vwap
```

`ofi` is `(aggressive_buy_volume - aggressive_sell_volume) / total_volume`.
`top_imbalance` is bid size divided by bid plus ask size.

### Bybit L2 collector (second venue)

Source: `EpochalQuant_Bot/src/bin/bybit_l2_collector.rs`.

Configured symbols: BTCUSDT, ETHUSDT, SOLUSDT. Public Bybit v5 linear streams
(`publicTrade` and `orderbook.1`), read-only, no credentials.

It writes under a venue-scoped root, leaving every existing Binance path
untouched:

```text
{data_dir}/bybit/{SYMBOL}/trades/...
{data_dir}/bybit/{SYMBOL}/orderbook/...
{data_dir}/bybit/{SYMBOL}/microstructure/{SYMBOL}-l2feat-YYYY-MM-DD.csv
```

Both venues distill through the same code (`research::l2_store`), so their
per-minute features are comparable by construction. Two hand-written definitions
of OFI would compare implementations as much as markets. Bybit reports the taker
side, which is translated to Binance's `is_buyer_maker` convention on ingest;
that translation is the one venue-specific correctness risk and is unit-tested,
because inverting it would silently flip OFI on one venue only.

It is deployed now, before any candidate exists, because L2 data cannot be
backfilled: confirming a Binance result on Bybit later would otherwise cost a
second 90 days.

### New Deribit options-surface collector

Source: `EpochalQuant_Bot/src/bin/options_surface_collector.rs`.

Configured underlyings: BTC and ETH. Interval: five minutes. No credentials are
needed; the collector calls public Deribit endpoints through the existing
read-only broker.

It writes a compact feature file instead of retaining full option chains:

```text
{data_dir}/{BTC,ETH}USDT/options_surface/{BTC,ETH}-deribit-surface.csv
  time_ms,dvol_pct,spot,expiry_ms,atm_call_iv_pct,atm_put_iv_pct,put_call_skew_pct
```

The snapshot is the nearest option expiry more than six hours away. ATM call and
put IV are the mark IVs of the closest strikes to the current spot. The source
retries three times with short exponential backoff before recording a failure.

Local smoke testing reached the collector but was blocked by temporary local DNS
resolution failures for `www.deribit.com`; this does not prove VPS connectivity.
The binary passed `cargo check --bin options_surface_collector`.

### Persistent Docker storage

All collectors mount the same named Docker volume:

```yaml
past_data:/app/past_data
```

The collector definitions live in the root `docker-compose.dokploy.yml`. The
options service is named `options-surface-collector`; Binance L2 is
`l2-collector`; Bybit L2 is `bybit-l2-collector`; OI/liquidations are
`collector`.

All continuous research ingestion is disabled in a normal production deployment:
the two L2 services use the `l2-research` profile; OI/liquidations use
`research-oi`; and options snapshots use `research-options`. This prevents
forward data capture from using the VPS transfer allocation when research is
not active. Enable only the workload needed for a planned capture window:

```sh
COMPOSE_PROFILES=l2-research docker compose -f docker-compose.dokploy.yml up -d
```

The `--sample-ms` option only samples what is persisted locally; it does not
reduce the full `aggTrade` WebSocket traffic. To reduce transfer during a
capture window, reduce the configured symbol list or stop the L2 services.

The backend Dockerfile builds and copies all four collector binaries, and the
publish smoke test verifies each of them inside the built image before the
image is pushed.

## 4. Ready-but-locked strategy test

Source: `EpochalQuant_Bot/scripts/l2_options_gate_test.py`.

This is a **research backtest only**, not a trading bot. It refuses to report a
result until it finds at least 90 complete UTC days of BOTH:

1. BTC per-minute L2 feature files; and
2. BTC Deribit options-surface snapshots.

The rule is deliberately fixed before data accrues; no parameter selection is
allowed:

1. At five-minute decision intervals, inspect the completed L2 minute.
2. Long if OFI >= 0.20 and top-book imbalance >= 0.55.
3. Short if OFI <= -0.20 and top-book imbalance <= 0.45.
4. Require spread <= 5 bps.
5. Require a calm options regime, calculated causally from prior 30-day
   snapshots: current DVOL <= its 75th percentile and put-call skew >= its 25th
   percentile.
6. Enter at the following minute's mid and exit five minutes later.
7. Deduct 15 bps round-trip cost.
8. Report a fixed chronological 60%/40% split. It has no train-time tuning.

The signal, thresholds, and holding period above are unchanged. The round-trip
cost was raised from 10 bps to 15 bps during the section 7 review, before any
data existed, because 10 bps did not cover perp taker fees plus the crossing
cost implied by mid fills. Raising it can only make the gate harder to pass.

The review also added three one-directional guards that can only remove trades or
reject days, never admit more:

- The entry and exit minutes must be exactly one and six minutes after the
  signal minute. Rows are per-minute, but a collection outage leaves holes, so
  stepping by row index alone silently converted "exit five minutes later" into
  a multi-hour position spanning the gap.
- A UTC day counts toward the 90 only when it is about 83% covered: 1,200 of
  1,440 L2 minutes, or 240 of 288 option snapshots. Previously a day holding a
  single row counted as a complete day.
- A regime decision older than one hour is treated as unknown rather than
  carried forward, so a stopped options collector blocks trading instead of
  implying a calm regime indefinitely.

The only advancement criterion is:

- at least 100 held-out trades;
- positive held-out average trade return after costs; and
- held-out t-statistic >= 2.0.

Passing this criterion does **not** authorize deployment. It only advances the
idea to bootstrap, latency, fill-model, capacity, and paper-trading checks.

Run it after collection is ready:

```sh
cd EpochalQuant_Bot
python3 scripts/l2_options_gate_test.py --data-dir past_data
```

Expected current result before deployment/data accumulation:

```text
L2 complete days: 0; option-surface complete days: 0; required: 90 each.
NOT READY: continue collection. No result is reported before the locked minimum history exists.
```

## 5. Deployment and verification

### Important deployment constraint

The local changes do not collect anything by themselves. A rebuilt backend image
that contains `options_surface_collector` must be published through the normal
Git/Dokploy deployment flow; then Dokploy must deploy the Compose definition
that includes the new service. Do not edit generated Compose files as a durable
deployment method.

After a normal Dokploy deploy, all research collectors stay off. To perform a
planned L2 capture, enable the `l2-research` profile in Dokploy (or use the
command above) and then use the VPS deployment directory discovered previously:

```sh
cd /etc/dokploy/compose/epochalquant-full-stack-ibvubd/code
docker compose -f docker-compose.yml ps \
  l2-collector bybit-l2-collector options-surface-collector collector
docker compose -f docker-compose.yml logs --since 10m \
  l2-collector bybit-l2-collector options-surface-collector collector
```

Verify actual files, not merely container status:

```sh
docker exec epochalquant-full-stack-ibvubd-collector-1 sh -lc \
  'tail -3 /app/past_data/BTCUSDT/open_interest/BTCUSDT-oi-live.csv'

docker exec <l2-container-name> sh -lc \
  'find /app/past_data/BTCUSDT/microstructure -type f | tail -3'

docker exec <options-container-name> sh -lc \
  'tail -3 /app/past_data/BTCUSDT/options_surface/BTC-deribit-surface.csv'
```

For L2, permanent `microstructure` files appear after a UTC day completes and
the janitor runs. Before that, verify advancing raw `trades` and `orderbook`
files. For options, the CSV should gain a row every five minutes.

### Automated data-quality check

Doing the above by hand answers "is it alive right now" once. A collector that
dies quietly afterwards costs 90 days before anyone notices, so
`EpochalQuant_Bot/scripts/collection_health.py` reports every source at once:
freshness, complete days (using the *same* thresholds as the gate test), missing
days, short days, and raw-file liveness for the current incomplete day. It exits
non-zero when any rate-based source is stale, missing, or future-dated, so it
can run on a schedule instead of being read by hand.

Against the shared volume on the VPS, with no Python needed on the host:

```sh
docker run --rm \
  -v epochalquant-full-stack-ibvubd_past_data:/data \
  -v "$PWD/EpochalQuant_Bot/scripts":/s python:3.12-slim \
  python3 /s/collection_health.py --data-dir /data
```

Confirm the volume's real name first with `docker volume ls | grep past_data`.
This should be the primary check after deploy, and on a schedule thereafter.

## 6. Storage budget

The full-volume budget is workload dependent because Binance aggregate-trade
traffic grows sharply during volatile periods.

Adding Bybit as a second venue roughly doubles the raw L2 line below. The
permanent per-minute features stay negligible; it is the 30-day raw archive that
dominates.

| Data | Retention | Planning estimate |
|---|---:|---:|
| Permanent per-minute L2 features, 3 symbols × 2 venues | permanent | ~0.3–0.5 GB/year |
| Permanent compact BTC/ETH options-surface snapshots | permanent | ~0.03 GB/year |
| Gzipped raw L2 books and aggregate trades, 3 symbols × 2 venues | 30 days | typically 6–20 GB; can exceed this in sustained high activity |

Reserve **40 GB** for the collector workload and **50 GB** for a comfortable
margin. The VPS previously reported a 95.82 GB root disk at 17.5% used, so it
had roughly 79 GB free at that observation — enough, but no longer with a wide
margin, so disk must actually be watched rather than assumed. Monitor real
Docker-volume growth; this estimate is not a quota. If disk becomes tight, the
first lever is `--retain-days` on the raw archives, which does not touch the
permanent per-minute features.

## 7. Claude Code review checklist — completed 2026-08-08

1. **Done.** Diffs inspected. `options_surface_collector` passes
   `cargo check --bin options_surface_collector` with no new warnings. Paths
   written match this document. One cosmetic defect: the collector's startup
   banner prints `{data_dir}/{BTC,ETH}/options_surface`, but it actually writes
   to `{data_dir}/{BTC,ETH}USDT/options_surface`. `live_collector` now retries
   OI four times and reconnects after five consecutive zero-frame liquidation
   minutes, which is the right direction: it converts a silent no-op into a
   restart.
2. **Done, with a gap now closed.** `scripts/publish_images.sh` builds and
   pushes the backend image, and Compose pins `pull_policy: always`, so build
   precedes start. However, the publish smoke test only checked
   `/app/epochalquant`; a missing or corrupt collector binary would have
   published cleanly and failed only at container start. The backend smoke test
   now covers all three collector binaries as well.
3. **Done.** `past_data` is declared as a named volume in the root Compose file
   and mounted at `/app/past_data` by `collector`, `l2-collector`, and
   `options-surface-collector`.
4. **Blocked.** Read-only SSH to the VPS was denied by the local sandbox
   permission policy, so no timestamp was verified across a UTC rollover. This
   is the largest remaining unknown and must be done by hand after deploy,
   using the commands in section 5.
5. **Done; three defects found and fixed.** See the guards listed in section 4.
   The hold-window defect was the serious one: a synthetic three-hour gap
   produced a single fabricated +4.9% trade, which is enough to carry the
   held-out t-statistic on its own. Latency handling is otherwise conservative
   (a full minute passes between the signal minute and the entry minute).
   Non-overlap holds: trade *n* exits on the same minute trade *n+1* enters.
   Two residual limitations are recorded rather than silently fixed:
   - The round-trip cost was **raised from 10 bps to 15 bps** and is now
     locked at that value. Binance USDT-perp taker fees alone are about 10 bps
     round trip, and filling at mid while admitting spreads up to 5 bps ignores
     roughly another 5 bps of crossing cost. Even 15 bps may prove light if the
     book widens during the very events that fire the signal, so a marginal
     pass should be re-checked at 20 bps before it advances.
   - Entry and exit both price at a minute's *average* mid, not an arrival
     price. Per-minute features cannot express a point-in-time fill. The bias
     runs in opposite directions on the two legs and is small, but a candidate
     that only passes marginally should be re-run against raw ticks, which are
     retained for 30 days.
6. Do not relax the 90-day gate or lower the held-out t-stat threshold after
   seeing the data. The section 4 guards were added before any data existed and
   all tighten the gate.
7. Do not deploy an execution strategy on the basis of this document or the
   first backtest result.

## 8. Remaining work, in order

Nothing below has been done: the collectors still write no data, and the review
above changed only local files.

1. Publish/deploy the new backend image and Compose definition. The Bot
   submodule changes (including `options_surface_collector.rs`) are still
   uncommitted, so nothing is deployable until they are committed and pushed.
2. Validate all three collection services on the VPS and monitor disk use.
   This is checklist item 4, which the review could not perform.
3. Accumulate 90 complete days with data-quality checks.
4. Run the locked L2/options test.
5. If it passes, conduct stronger validation before paper trading.
6. Cross-venue confirmation is now collecting rather than pending: the Bybit
   collector ships alongside the Binance one so both 90-day clocks run
   together. Nothing compares them yet — that is only worth writing if a
   candidate survives the gate.
