# EpochalQuant — Functional & Non-Functional Requirements

**Date**: 2026-05-12
**Status**: Living document
**Companion**: [SPEC.md](SPEC.md) (detailed feature spec), [OPERATIONS.md](OPERATIONS.md) (runbook)

This document specifies *what the system must do* (functional) and *how well it must do it* (non-functional), with concrete numbers for users, bot capacity, research workloads, and availability. Numbers reflect the current production tier limits in [EpochalQuant_Bot/src/api/free_tier.rs](EpochalQuant_Bot/src/api/free_tier.rs) and current single-VPS deployment ([dokploy/backend.compose.yml](dokploy/backend.compose.yml)).

---

## 1. Users

### 1.1 User personas
| Persona | Description | Primary surface |
| --- | --- | --- |
| Trader (Retail) | Creates/runs bots, places manual trades, watches performance. | Web UI, Telegram, Discord |
| Trader (Power) | Runs many bots, backtests heavily, uses copy-trading and sniper. | Web UI, REST/gRPC API |
| Quant / Fund operator | Treats EpochalQuant as execution + research infra. | gRPC, GraphQL, programmatic |
| Affiliate / Reseller | Earns from referrals, manages reseller links. | Affiliate dashboard |
| Business Admin | Manages tiers, compliance, abuse, refunds. | Admin console |
| Platform Operator (us) | Deploys, scales, responds to incidents. | Dokploy, Netdata, logs |

### 1.2 User capacity targets

| Horizon | Registered users | Daily active users (DAU) | Concurrent users (peak) |
| --- | --- | --- | --- |
| MVP (now, single VPS) | up to 5,000 | up to 500 | 100 |
| 6-month target | 25,000 | 2,500 | 500 |
| 12-month target | 100,000 | 10,000 | 2,000 |
| Enterprise / Fund tier (any horizon) | n/a | n/a | Sized per contract |

> Capacity beyond MVP requires moving Postgres/Cassandra/Valkey off the single VPS and horizontally scaling the bot service. See [EpochalQuant_Bot/docs/sharding/](EpochalQuant_Bot/docs/sharding/).

### 1.3 Authentication & identity (functional)
- **FR-USR-001** — Users authenticate with email + Argon2id-hashed password, issued JWT access + refresh tokens.
- **FR-USR-002** — OAuth login via Google and X is configurable per-environment.
- **FR-USR-003** — Refresh tokens are persisted and revocable per session.
- **FR-USR-004** — Free-tier (Starter) registration is open and does not require billing.
- **FR-USR-005** — Account lockout after repeated failed logins; admin unlock available via [scripts/admin_unlock_login.sh](scripts/admin_unlock_login.sh).

---

## 2. Bots (capacity & lifecycle)

### 2.1 Bot quotas per user tier
Source of truth: [EpochalQuant_Bot/src/api/free_tier.rs](EpochalQuant_Bot/src/api/free_tier.rs).

| Tier | Price (USD/mo) | Active bots | Limit orders | DCA strategies | Sniper configs | Copy-trading wallets | Backtests/day | API calls/day | Monthly volume cap (USD) | Perf fee |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Starter | Free | 1 | 1 | 1 | 0 | 0 | 2 | 50 | 1,000 | 0% |
| Basic | 27.70 | 3 | 4 | 2 | 1 | 1 | 10 | 800 | 5,000 | 16.9% |
| Pro | 77.70 | 10 | 16 | 8 | 2 | 4 | 50 | 8,000 | 8,000 | 13.9% |
| Advanced | 147.70 | 25 | 40 | 20 | 4 | 8 | 200 | 40,000 | 60,000 | 9.9% |
| VIP | 277.70 | 50 | 150 | 80 | 8 | 20 | 1,000 | 150,000 | 250,000 | 5.9% |
| Fund | 477.70 | 100 | 500 | 200 | 20 | 100 | 5,000 | 500,000 | 1,000,000 | 2.9% |
| Enterprise | Contract | Custom | Custom | Custom | Custom | Custom | Custom | Custom | Custom | 5–15% negotiated |

### 2.2 Platform-wide bot capacity
| Horizon | Concurrent active bots (platform) | Peak orders/sec (platform) |
| --- | --- | --- |
| MVP (single VPS) | 5,000 | 50 |
| 6 months | 25,000 | 250 |
| 12 months | 100,000 | 1,000 |

> Horizontal scaling is supported via database-backed bot distribution across instances (**NFR-SCL-003**).

### 2.3 Bot lifecycle (functional)
- **FR-BOT-001** — Create a bot with broker, symbol, strategy, position sizing, and risk parameters.
- **FR-BOT-002** — List bots, view per-bot performance, P&L, drawdown, win-rate, Sharpe.
- **FR-BOT-003** — Start, stop, pause, and delete bots; state transitions are atomic and auditable.
- **FR-BOT-004** — Bots survive instance restart by being claimed from a shared store (Postgres/Cassandra).
- **FR-BOT-005** — A user cannot exceed their tier's `active_bots` cap; the API returns 402/403 with the cap.
- **FR-BOT-006** — Bot state changes are emitted as events for the dashboard and the Telegram/Discord bridges.

### 2.4 Supported brokers
- Binance Spot, Binance Futures, Coinbase Pro, Kraken, Kraken Futures — see **FR-BRK-001** in SPEC.md.
- On-chain venues are tracked in [SOLANA.md](SOLANA.md) and [MULTICHAIN.md](MULTICHAIN.md).

---

## 3. Trading operations (functional)

- **FR-TRD-001** — Manual buy/sell with limit, market, and stop variants where the broker supports them.
- **FR-TRD-002** — Per-bot trade history is returned chronologically and is exportable (CSV/JSON).
- **FR-TRD-003** — Real-time market data via WebSocket `GET /ws/market-data?broker={broker}&symbol={symbol}&interval_secs={1..60}` and REST polling.
- **FR-TRD-004** — Limit orders, DCA, sniper, and copy-trading are gated by tier quotas.
- **FR-TRD-005** — All orders pass centralized risk checks (max position, max daily loss, per-symbol cap) before submission.
- **FR-TRD-006** — Order submissions are idempotent on a client-supplied request ID; retries do not double-fill.

---

## 4. Research: Backtests & Monte-Carlo

Source: [EpochalQuant_Bot/src/api/backtest.rs](EpochalQuant_Bot/src/api/backtest.rs), [EpochalQuant_Bot/src/api/monte_carlo.rs](EpochalQuant_Bot/src/api/monte_carlo.rs).

### 4.1 Backtest functional requirements
- **FR-BT-001** — Submit a backtest for a strategy with broker, symbol, timeframe, date range, and parameters.
- **FR-BT-002** — Results include equity curve, trade list, P&L, drawdown, win-rate, Sharpe, Sortino, exposure.
- **FR-BT-003** — Backtests run asynchronously; the API returns a `backtest_id` and the client polls status.
- **FR-BT-004** — Backtest history is per-user and per-bot; results are stored in Cassandra and retrievable for 90 days (Starter–Basic) or 1 year (Pro+).
- **FR-BT-005** — Daily backtest count is rate-limited per tier per UTC day (see table in §2.1). Quota exhaustion returns 429 with reset time.
- **FR-BT-006** — A single backtest may consume up to 5 minutes of compute on Starter, up to 30 minutes on Fund tier.
- **FR-BT-007** — A "Re-run with new fees" tool exists for replaying historical backtests with adjusted fee assumptions ([EpochalQuant_Bot/src/bin/rerun_with_new_fees.rs](EpochalQuant_Bot/src/bin/rerun_with_new_fees.rs)).

### 4.2 Monte-Carlo functional requirements
- **FR-MC-001** — Submit a Monte-Carlo simulation referencing a `bot_id`, with N iterations and initial balance.
- **FR-MC-002** — Results include mean final balance, std-dev, max drawdown, win-rate, Sharpe, and full parameter set.
- **FR-MC-003** — Simulations persist in `monte_carlo_simulations` (Cassandra) and are listable by user and by bot.
- **FR-MC-004** — Iteration cap is tier-dependent: 1,000 (Starter), 10,000 (Basic), 100,000 (Pro+), unlimited (Enterprise contract).
- **FR-MC-005** — Monte-Carlo runs are charged against the same daily research budget as backtests (one MC = one backtest unit, but a fund tier may negotiate a separate quota).

### 4.3 Research workload sizing
| Tier | Backtests/day | Max MC iterations | Compute budget/day (CPU·min) |
| --- | --- | --- | --- |
| Starter | 2 | 1,000 | 10 |
| Basic | 10 | 10,000 | 60 |
| Pro | 50 | 100,000 | 300 |
| Advanced | 200 | 100,000 | 1,200 |
| VIP | 1,000 | 100,000 | 6,000 |
| Fund | 5,000 | unlimited | 30,000 |
| Enterprise | Custom | Custom | Custom |

> Platform-wide research budget (MVP): 10 CPU cores reserved for research, capped at 80% utilization before queuing. Excess work is queued FIFO per user.

---

## 5. APIs & integrations (functional)

- **FR-API-001** — REST API for bot lifecycle, trading, brokers, billing, research.
- **FR-API-002** — gRPC service for low-latency trading workflows.
- **FR-API-003** — GraphQL endpoint at `/graphql` with subscriptions at `/graphql/ws` where implemented.
- **FR-API-004** — All authenticated endpoints validate JWT issuer and audience.
- **FR-API-005** — Per-tier API rate limits enforced at both the Frontend edge (Governor) and Backend.
- **FR-API-006** — Telegram bot ([EpochalQuant_Telegram](EpochalQuant_Telegram)) and Discord bot ([EpochalQuant_Discord](EpochalQuant_Discord)) mirror the core trading command set.

---

## 6. Billing & monetization (functional)

- **FR-BILL-001** — Eight tiers (Starter → Enterprise) with quota limits as in §2.1.
- **FR-BILL-002** — Stripe checkout and webhook flows are implemented and configuration-gated.
- **FR-BILL-003** — Trial tier and trial length are configurable; webhook updates downgrade users on subscription end.
- **FR-BILL-004** — Performance-fee billing computes fees in basis points off realized profits per tier.
- **FR-BILL-005** — Referral, affiliate, and reseller programs are configurable (chain ID, RPC, depth, percentages) — see SPEC.md §4.7.

---

## 7. Non-Functional Requirements

### 7.1 Availability
| Surface | Target uptime | Allowed monthly downtime | Notes |
| --- | --- | --- | --- |
| Trading engine (order submission) | **99.9%** | 43 min | Highest-criticality. Loss of revenue if down. |
| REST/gRPC API | 99.9% | 43 min | |
| Market-data WebSocket | 99.5% | 3 h 36 min | Reconnect-tolerant clients. |
| Web frontend | 99.5% | 3 h 36 min | |
| Telegram/Discord bots | 99.0% | 7 h 12 min | Best-effort; degrade gracefully. |
| Backtest/Monte-Carlo execution | 99.0% | 7 h 12 min | Async; users tolerate retries. |
| Admin/internal tools | 95.0% | n/a | |

- **NFR-AVL-001** — External uptime is verified by UptimeRobot pinging `/health` every 5 minutes ([monitoring/uptime_robot.md](monitoring/uptime_robot.md)).
- **NFR-AVL-002** — Planned maintenance windows are announced ≥ 24 h in advance and excluded from SLA accounting.
- **NFR-AVL-003** — Critical user-facing incidents (P0) require an internal RCA within 5 business days.
- **NFR-AVL-004** — RPO (data loss tolerance): ≤ 24 h for non-trade data, ≤ 5 min for trade & order history.
- **NFR-AVL-005** — RTO (restore time): ≤ 4 h for full-stack recovery from VPS loss.
- **NFR-AVL-006** — Backups: Cassandra snapshot, Valkey RDB, and Postgres dump run daily ([scripts/](scripts/)).

### 7.2 Performance & latency
- **NFR-PRF-001** — API p50 latency ≤ 100 ms, p95 ≤ 300 ms, p99 ≤ 800 ms (excluding broker round-trip).
- **NFR-PRF-002** — Order submission to broker p95 ≤ 500 ms end-to-end.
- **NFR-PRF-003** — WebSocket market-data fan-out delivers updates with ≤ 250 ms server-side latency.
- **NFR-PRF-004** — Frontend Time-to-Interactive ≤ 3 s on a cold load over a 10 Mbps connection.
- **NFR-PRF-005** — A 1-year, 1-symbol, 1-minute backtest completes in ≤ 60 s on Pro tier hardware.

### 7.3 Scalability
- **NFR-SCL-001** — Horizontal scaling across bot service instances is supported.
- **NFR-SCL-002** — WebSocket market-data handlers scale with the number of subscribed symbols, not users.
- **NFR-SCL-003** — Database-backed bot distribution lets multiple instances co-own the bot fleet.
- **NFR-SCL-004** — Research compute is queueable and isolatable from the trading hot path (separate pool).

### 7.4 Reliability & correctness
- **NFR-REL-001** — Order execution is deterministic and never silently fails; every attempt produces a logged outcome.
- **NFR-REL-002** — Concurrent trading across symbols is safe — no shared mutable state without explicit locking.
- **NFR-REL-003** — Broker failures surface as typed errors with retry policy; transient errors retry with backoff.
- **NFR-REL-004** — Idempotency keys are honored on all order endpoints.
- **NFR-REL-005** — Bots are restart-safe: a crashed instance does not orphan open positions.

### 7.5 Security & privacy
- **NFR-SEC-001** — Passwords hashed with Argon2id (min memory cost configured).
- **NFR-SEC-002** — Broker API keys and other secrets encrypted at rest with AES-256-GCM.
- **NFR-SEC-003** — JWT validation enforces issuer and audience on every protected request.
- **NFR-SEC-004** — Per-tier rate limiting at both edge (Traefik per-IP) and app (Governor per-user-tier).
- **NFR-SEC-005** — Input validation and parameterized queries throughout; no string concatenation into SQL/CQL.
- **NFR-SEC-006** — TLS 1.2+ everywhere; Let's Encrypt managed by Traefik.
- **NFR-SEC-007** — PII access is logged; data-export and account-deletion endpoints exist.
- **NFR-SEC-008** — Secrets are injected at runtime (Dokploy env vars / secret manager), never committed.

### 7.6 Observability
- **NFR-OBS-001** — Audit logs (auth, billing, order lifecycle) retained ≥ 365 days.
- **NFR-OBS-002** — Trade history retained for the lifetime of the account.
- **NFR-OBS-003** — System metrics via Netdata on port 19999 (IP-restricted), see [monitoring/](monitoring/).
- **NFR-OBS-004** — Structured JSON logs with `instance_id`, `user_id`, `bot_id`, `request_id`.
- **NFR-OBS-005** — Alerting on: Cassandra CPU saturation, Valkey evictions > 0, API p95 > threshold, /health failing.
- **NFR-OBS-006** — Exportable compliance reports for trade history, billing, and access logs.

### 7.7 Maintainability & operability
- **NFR-MTN-001** — All integrations are environment-driven; no hardcoded URLs or keys.
- **NFR-MTN-002** — Deployment is via Docker Compose (Dokploy) today and K8s-ready (manifests under [k8s/](k8s/)).
- **NFR-MTN-003** — Brokers, strategies, and API layers are modular and replaceable independently.
- **NFR-MTN-004** — Database migrations run automatically at startup; a "migrations-only" mode exists for one-shot runs.
- **NFR-MTN-005** — Load tests under [loadtest/](loadtest/) (k6) gate any production-impacting change.

### 7.8 Compliance & data
- **NFR-CMP-001** — Account deletion removes PII within 30 days; financial records retained per applicable jurisdiction.
- **NFR-CMP-002** — GDPR-style data export endpoint returns user data in machine-readable form.
- **NFR-CMP-003** — Webhook signatures (Stripe, etc.) are verified before processing.

---

## 8. Roadmap / target-state requirements

Tracked separately, summarized for context:
- **FR-ROAD-001** — Copy trading with wallet-follow, filters, and performance tracking.
- **FR-ROAD-002** — Limit orders with price / percentage / market-cap triggers.
- **FR-ROAD-003** — DCA automation across CEX + DEX.
- **FR-ROAD-004** — Sniper for newly launched tokens (Solana first; see [SOLANA.md](SOLANA.md)).
- **FR-ROAD-005** — Portfolio aggregation across CEX, DEX, and DeFi positions.
- **FR-ROAD-006** — Multi-tenant orgs with RBAC and tenant isolation.
- **FR-ROAD-007** — Execution orchestration with idempotency, retries, lifecycle store.
- **FR-ROAD-008** — Centralized risk controls and audit logging across all order paths.

---

## 9. Out of scope
1. Strategy design or profitability guarantees for end users.
2. Regulatory licensing / brokerage compliance certifications.
3. Broker integrations not explicitly listed in §2.4.
4. Custody of user funds — the platform never holds withdrawable balances.

---

## 10. Acceptance criteria (MVP)
1. A new user can register on the Starter tier and run 1 bot end-to-end on a supported broker.
2. A paying user can upgrade via Stripe and immediately receive the higher quota.
3. A backtest and a Monte-Carlo simulation can each be submitted, completed, and retrieved via API.
4. The trading engine sustains 50 orders/sec for 5 minutes in the k6 ramp test with p95 ≤ 500 ms.
5. UptimeRobot reports ≥ 99.9% on `/health` over a rolling 30-day window.
6. All security baselines in §7.5 are enforced; security review in [scripts/](scripts/) passes.
