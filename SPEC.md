# EpochalQuant SaaS Trading Platform - Specification

**Date**: 2026-02-23  
**Status**: Draft (based on current repo + configuration)  
**Scope**: Trading bot SaaS for end users and business stakeholders.

## 1. Purpose
Define the functional and non-functional requirements for the EpochalQuant trading bot SaaS, covering user-facing features, platform capabilities, and operational/business needs.

## 2. In-Scope Systems
1. Backend trading engine and APIs (REST/gRPC/optional GraphQL).
2. Frontend web app and static assets.
3. Payment and tiering infrastructure (Stripe integration, currently disabled but implemented).
4. Telegram and Discord bot interfaces.
5. Deployment and operations (Docker/K8s, environment configuration).

## 3. Personas
1. **Trader (End User)**: Creates and runs bots, monitors performance, places manual trades.
2. **Business Admin**: Manages tiers, access, compliance, and platform health.
3. **Partner/Affiliate/Reseller**: Uses referral or reseller programs and reporting.
4. **Platform Operator**: Operates infrastructure, scaling, and incident response.

## 4. Functional Requirements

### 4.1 Authentication & Identity
1. **FR-AUTH-001**: Users can authenticate using JWT access and refresh tokens.
   - Acceptance: Successful login returns valid JWTs with configured issuer/audience.
2. **FR-AUTH-002**: OAuth login can be enabled for Google and X with configured redirect/base URLs.
   - Acceptance: OAuth flow completes and results in session/JWT creation.
3. **FR-AUTH-003**: Cookie security and proxy trust are configurable via environment variables.
   - Acceptance: Configuration flags affect cookie/headers behavior.

### 4.2 Bot Management
1. **FR-BOT-001**: Users can create bots with broker, symbol, strategy, and position sizing.
   - Acceptance: API returns bot ID and persists configuration.
2. **FR-BOT-002**: Users can list bots and view details and performance.
   - Acceptance: API returns bot list and performance metrics per bot.
3. **FR-BOT-003**: Users can start and stop bots.
   - Acceptance: Bot transitions to running or stopped state.

### 4.3 Trading Operations
1. **FR-TRD-001**: Users can place manual buy/sell orders.
   - Acceptance: Order is submitted to broker and recorded in history.
2. **FR-TRD-002**: Users can retrieve trading history per bot.
   - Acceptance: API returns chronologically ordered trades.
3. **FR-TRD-003**: Real-time market data is accessible via WebSocket and REST.
   - Acceptance: Market data API returns values for broker + symbol.
   - WebSocket: `GET /ws/market-data?broker={broker}&symbol={symbol}&interval_secs={1..60}`

### 4.4 Broker Integrations
1. **FR-BRK-001**: System supports Binance Spot and Futures, Coinbase Pro, Kraken, Kraken Futures.
   - Acceptance: Broker list endpoint returns supported brokers.
2. **FR-BRK-002**: Broker symbol discovery is available per broker.
   - Acceptance: API returns symbols for a broker.

### 4.5 APIs and Integrations
1. **FR-API-001**: REST API exposes bot lifecycle, trading, and broker info endpoints.
   - Acceptance: Documented endpoints respond and authorize correctly.
2. **FR-API-002**: gRPC endpoints are exposed for core trading workflows.
   - Acceptance: gRPC service is reachable at configured port.
3. **FR-API-003**: GraphQL endpoints are exposed where implemented.
   - Acceptance: GraphQL endpoint is reachable at `/graphql` and subscriptions at `/graphql/ws`.

### 4.6 Pricing, Tiers, and Billing
1. **FR-BILL-001**: Subscription tiers exist with quota limits (bots, simulations, backtests/day).
   - Acceptance: Tier mapping matches configured values.
2. **FR-BILL-002**: Stripe checkout and webhook flows can be enabled via configuration.
   - Acceptance: Checkout creates session; webhook updates user tier.
3. **FR-BILL-003**: Trial tier and trial length are configurable.
   - Acceptance: New users get configured trial tier and duration.

### 4.7 Referral, Affiliate, and Reseller
1. **FR-REF-001**: Referral chain parameters are configurable (chain, chain ID, RPC).
   - Acceptance: On-chain configs load from environment.
2. **FR-AFF-001**: Affiliate depth and tier percentages are configurable.
   - Acceptance: Affiliate calculations respect configured tiers.
3. **FR-RES-001**: Reseller links and pricing rules are configurable.
   - Acceptance: Reseller pricing uses configured discount tiers.

### 4.8 Messaging Bots
1. **FR-MSG-001**: Telegram bot mirrors core trading commands.
   - Acceptance: Command execution maps to backend endpoints.
2. **FR-MSG-002**: Discord bot mirrors Telegram command set.
   - Acceptance: Commands execute successfully via Discord.

### 4.9 Ops & Runtime Controls
1. **FR-OPS-001**: System can run in “migrations only” mode.
   - Acceptance: Startup runs migrations and exits when enabled.
2. **FR-OPS-002**: Counter reset and predefined broker toggles are supported.
   - Acceptance: Toggles alter startup behavior.
3. **FR-OPS-003**: Instance metadata (instance ID, pod name) can be injected by runtime.
   - Acceptance: Metadata visible in logs or metrics.

## 5. Roadmap / Target-State Functional Requirements
1. **FR-ROAD-001**: Copy trading with wallet follow, filters, performance tracking.
2. **FR-ROAD-002**: Limit orders with price/percentage/market cap triggers.
3. **FR-ROAD-003**: DCA automation.
4. **FR-ROAD-004**: Sniper trades for newly launched tokens.
5. **FR-ROAD-005**: Portfolio aggregation across CEX/DEX/DeFi.
6. **FR-ROAD-006**: Multi-tenant orgs/roles with RBAC and tenant isolation.
7. **FR-ROAD-007**: Execution orchestration with idempotency, retries, lifecycle store.
8. **FR-ROAD-008**: Centralized risk controls and audit logging.

## 6. Non-Functional Requirements

### 6.1 Security & Privacy
1. **NFR-SEC-001**: Passwords must use Argon2id hashing.
2. **NFR-SEC-002**: API keys and sensitive secrets must be encrypted (AES-256-GCM).
3. **NFR-SEC-003**: JWT validation must enforce issuer and audience for all API layers.
4. **NFR-SEC-004**: Rate limiting must be enforced per tier.
5. **NFR-SEC-005**: Input validation and SQL injection prevention are mandatory.

### 6.2 Reliability & Correctness
1. **NFR-REL-001**: Order execution must be deterministic and not silently fail.
2. **NFR-REL-002**: Trading engine must handle concurrent trading across symbols.
3. **NFR-REL-003**: Broker failures must surface errors and retry policy.

### 6.3 Scalability & Performance
1. **NFR-SCL-001**: Horizontal scaling across instances must be supported.
2. **NFR-SCL-002**: WebSocket market data handling must support real-time processing.
3. **NFR-SCL-003**: Database-backed bot distribution supports multi-instance routing.

### 6.4 Observability & Compliance
1. **NFR-OBS-001**: Audit logs and trade history must be retained.
2. **NFR-OBS-002**: Metrics and tracing should be exposed for core workflows.
3. **NFR-OBS-003**: Exportable reports for compliance and user reporting.

### 6.5 Maintainability & Operability
1. **NFR-MTN-001**: Environment-driven configuration for all integrations.
2. **NFR-MTN-002**: Containerized deployment via Docker and K8s manifests.
3. **NFR-MTN-003**: Modular architecture to isolate brokers, strategies, and API layers.

## 7. Assumptions
1. Production secrets are injected via a secure secret manager or runtime.
2. Stripe integration requires enabling dependencies and route wiring.
3. Multi-tenant B2B architecture is target state, not fully implemented.

## 8. Out of Scope
1. End-user trading strategy design and profitability guarantees.
2. Regulatory licensing or brokerage compliance requirements.
3. Any broker integrations not explicitly listed.

## 9. Acceptance Criteria Summary (MVP)
1. Users can authenticate, create bots, start/stop them, and place trades.
2. Market data and trade history are accessible via API.
3. Brokers are discoverable and functional.
4. Security baseline (hashing, encryption, validation, rate limiting) is enforced.
5. Deployment works via Docker and environment configuration.
