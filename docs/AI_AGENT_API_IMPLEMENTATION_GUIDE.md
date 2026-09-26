# EpochalQuant AI Agent API Implementation Guide

This document is written for an AI agent, solutions engineer, or developer assistant that needs to explain the EpochalQuant API to third parties who want to integrate with it.

It is not just a route dump. It explains:

- which service to target
- which routes are public vs authenticated
- which APIs are direct product APIs vs internal platform APIs
- how auth works
- which workflows map to which endpoints
- what each major endpoint family is for

The guide is based on the current implementation in:

- `EpochalQuant_Bot/src/api/mod.rs`
- `EpochalQuant_Bot/src/bin/main.rs`
- `EpochalQuant_Bot/src/graphql/mod.rs`
- `EpochalQuant_Bot/src/grpc/mod.rs`
- `EpochalQuant_Agent/src/main.rs`
- `EpochalQuant_Frontend/backend/src/main.rs`

## 1. What Exists

EpochalQuant currently exposes four relevant API surfaces:

1. Core trading backend
   - Main business API for bots, trading, research, portfolio, copy trading, risk, orgs, credentials, reports, and product APIs.
   - Transport: REST, WebSocket, GraphQL, gRPC/gRPC-web.

2. Frontend backend / BFF
   - A frontend-facing proxy and application backend.
   - Mirrors many core `/api/*` routes.
   - Also adds identity, billing, newsletter, affiliate, reseller, blog, marketplace, wallet, notifications, and agent-chat routes.

3. Agent service
   - A small chat service with `/health` and `/chat`.
   - Used directly by Telegram/Discord clients and indirectly by the frontend BFF.

4. Real-time channels
   - WebSocket endpoints for bot streams, public copy-trading streams, and live market data.
   - GraphQL subscriptions for bot and market updates.

## 2. Which API Surface Should an Integrator Use?

If an external developer asks "which EpochalQuant API should I implement against?", use this rule:

1. Use the frontend backend `/api/*` surface for browser-facing or app-facing integrations.
   - It is the most integration-friendly entrypoint.
   - It includes app-specific routes that do not exist on the core trading service.
   - It proxies most core trading routes.

2. Use the core product API routes when selling API access by credits or API keys.
   - These are the `/api/products/*` routes.
   - They support either JWT bearer auth or API-key-based access.

3. Use the core trading backend directly only when the implementer specifically wants the underlying trading platform service.
   - Good for internal service-to-service integration.
   - Less ideal for public web integration because the BFF already handles several frontend concerns.

4. Use the agent service only for conversational support/chat features.
   - Direct service route: `/chat`
   - Frontend/BFF route: `/api/agent/chat`

## 3. Ports and Runtime Layout

From the current server code:

- Core HTTP API defaults to `PORT=5000`
- Core gRPC defaults to `GRPC_PORT=5001`
- Agent HTTP service defaults to `PORT=3000`
- Core HTTP exposes `/health`
- Core GraphQL exposes `/graphql` and `/graphql/ws`
- Core WebSockets expose `/ws/*`

In practice, the frontend backend usually sits in front of the core service and forwards requests.

## 4. Authentication Model

There are three major auth modes.

### 4.1 Public routes

These do not require login. Examples:

- `/health`
- `/api/fees`
- `/api/tiers`
- `/api/business/request`
- `/api/public/*`
- `/api/solana/quote`
- `/api/evm/quote`
- `/api/products/catalog`

### 4.2 JWT bearer auth

Most authenticated platform APIs use access tokens.

Typical auth header:

```http
Authorization: Bearer <access_token>
```

Login returns:

- `access_token`
- `refresh_token`
- `expires_in`
- `token_type`

The core login handler validates username/password against Postgres and persists refresh-token session metadata.

### 4.3 Product API auth

Product APIs support two access patterns:

1. JWT bearer token
   - Full user access without charging shared-wallet credits.

2. API key (`eqapi_live_...`)
   - Intended for AI agents and scripts. Created by the account owner on the profile page ("Developer API keys") or via `POST /api/products/keys`; listed with `GET /api/products/keys`, revoked with `DELETE /api/products/keys/{key_id}`.
   - Sent as `x-api-key: <key>` or `Authorization: ApiKey <key>`.
   - Paid plans only: key creation and every API-key call are refused for `UserTier::Free` with 403 `paid_plan_required` (a downgraded user's keys stop working without being revoked; list/revoke stay open).
   - Acts as the owner, bounded by the owner's tier limits. No credits are charged (`DEFAULT_CREDITS_PER_CALL = 0`); each call is still logged to `api_product_usage`.
   - Auth failures return real status codes: 401 (missing/unknown/revoked/expired key), 403 (key lacks the product permission).
   - A remote MCP server at `<site>/mcp` (Streamable HTTP, stateless, `EpochalQuant_Frontend/backend/src/mcp.rs`) exposes the same routes as tools and forwards each call with the caller's key, so auth and limits are identical. It also accepts the key as `Authorization: Bearer eqapi_live_...`.
   - Agents onboard by reading `<site>/SKILL.md`, served by the frontend backend from `EpochalQuant_Frontend/backend/agent/SKILL.md`.

## 5. Service-by-Service Breakdown

## 5.1 Core Trading Backend

This is the main business API. It owns:

- users
- bots
- trading
- research
- broker integrations
- portfolio
- credentials
- risk
- audit
- reports
- organizations
- copy trading
- limit orders
- DCA
- sniper configs
- on-chain quote/swap APIs
- productized API sales controls

### Public Core Routes

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Core liveness endpoint. |
| `POST` | `/api/auth/register` | Free-tier registration flow. |
| `GET` | `/api/fees` | Returns current fee model summary. |
| `GET` | `/api/tiers` | Returns all platform tiers. |
| `GET` | `/api/tiers/capabilities` | Capability matrix by tier. |
| `GET` | `/api/tiers/free` | Free/starter tier info. |
| `GET` | `/api/tiers/starter` | Alias of free-tier info in current code. |
| `GET` | `/api/products/catalog` | Lists the commercial API products and credit pricing model. |
| `POST` | `/api/business/request` | B2B inbound lead capture for enterprise/business sales. |
| `POST` | `/api/leads/events` | Records anonymous or semi-public lead-scoring events. |
| `GET` | `/api/public/tokens` | Returns supported public token lists by chain family. |
| `GET` | `/api/public/prices` | Public market prices snapshot. |
| `GET` | `/api/public/gas` | Public gas/fee estimates by chain. |
| `GET` | `/api/public/copy-trading/sources` | Public copy-trading source list. |
| `POST` | `/api/public/quote` | Quick public quote estimator. |
| `POST` | `/api/public/estimate` | Public transaction cost estimation. |
| `POST` | `/api/solana/quote` | Solana swap quote builder. |
| `POST` | `/api/solana/swap` | Solana swap execution submission. |
| `GET` | `/api/solana/status/{signature}` | Solana transaction status lookup. |
| `GET` | `/api/evm/chains` | Supported EVM chains. |
| `POST` | `/api/evm/quote` | EVM swap quote builder. |
| `POST` | `/api/evm/build-tx` | Builds an EVM transaction payload for client signing. |
| `POST` | `/api/evm/swap` | EVM swap execution submission. |
| `GET` | `/api/evm/status/{chain}/{tx_hash}` | EVM transaction status lookup. |

### Authenticated Core Routes

#### Auth and session-adjacent

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/login` | Username/password login. Returns access and refresh tokens. |
| `POST` | `/api/internal/users/subscription-tier` | Internal tier sync route. |
| `POST` | `/api/internal/users/mirror` | Internal mirror/upsert of user data. |

#### User account and admin

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/users` | Creates a user record. |
| `GET` | `/api/users/me` | Returns current user profile. |
| `PUT` | `/api/users/me` | Updates current user profile/settings. |
| `DELETE` | `/api/users/me` | Deletes current user. |
| `GET` | `/api/users/me/volume-addons` | Lists purchasable or assigned volume add-ons. |
| `POST` | `/api/users/me/volume-addons/purchase` | Requests purchase of a volume add-on pack. |
| `GET` | `/api/admin/users` | Admin list of users. |
| `GET` | `/api/admin/users/{id}` | Admin get single user. |
| `PUT` | `/api/admin/users/{id}` | Admin update user billing/tier/status/profile flags. |
| `DELETE` | `/api/admin/users/{id}` | Admin delete/deactivate user. |
| `GET` | `/api/admin/users/{id}/audit-events` | Admin view audit trail for a user. |
| `GET` | `/api/admin/volume-addons` | Admin list of addon packs. |
| `PUT` | `/api/admin/volume-addons/{code}` | Admin create/update addon pack definition. |

Important request models:

- `AdminUpdateUserRequest`
  - supports fields like `tier`, `billing_model`, `payment_mode`, `default_payment_method`, `allowed_payment_methods`, `performance_fee_bps`, `is_active`, `email_verified`, `two_factor_enabled`
- `PurchaseVolumeAddonRequest`
  - `pack_code`
  - optional `payment_method`

#### Trading bots

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/bots` | List bots for current user, with optional filters. |
| `POST` | `/api/bots` | Create a trading bot. |
| `GET` | `/api/bots/indicators` | Returns all supported technical indicators. |
| `GET` | `/api/bots/ml/features` | Lists ML features exposed for bot ML workflows. |
| `POST` | `/api/bots/{id}/ml/train` | Starts or triggers ML training. |
| `POST` | `/api/bots/{id}/ml/predict` | Runs ML prediction for a bot. |
| `GET` | `/api/bots/{id}/ml/status` | ML status for the bot. |
| `GET` | `/api/bots/{id}` | Get bot details. |
| `PUT` | `/api/bots/{id}` | Update bot config. |
| `DELETE` | `/api/bots/{id}` | Delete bot. |
| `POST` | `/api/bots/{id}/start` | Start bot execution. |
| `POST` | `/api/bots/{id}/stop` | Stop bot execution. |
| `GET` | `/api/bots/{id}/performance` | Returns bot performance metrics. |
| `GET` | `/api/bots/{id}/technical-indicators` | Latest computed indicators for the bot. |
| `POST` | `/api/bots/manual-order` | Submit a manual order linked to a bot context. |

What this family does:

- creates and manages algorithmic trading bots
- handles lifecycle state
- exposes performance and indicator telemetry
- adds ML helper functionality on top of bot configs

#### Trading execution

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/trading/buy` | Manual buy order. |
| `POST` | `/api/trading/sell` | Manual sell order. |
| `GET` | `/api/trading/history/{bot_id}` | Trading history for a bot. |

#### Credentials vault

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/credentials` | Lists saved credentials, optionally scoped to an org. |
| `POST` | `/api/credentials` | Stores broker/API credentials in the vault. |
| `POST` | `/api/credentials/{id}/rotate` | Rotates secrets for a stored credential record. |
| `DELETE` | `/api/credentials/{id}` | Revokes/deactivates the credential. |

Important request models:

- `CreateCredentialRequest`
  - optional `org_id`
  - `broker`
  - `label`
  - `api_key`
  - `secret_key`
  - optional `passphrase`
- `RotateCredentialRequest`
  - same secret payload shape, used to replace live secrets

#### Risk controls

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/risk/limits` | Reads user-level or org-level risk limits. |
| `POST` | `/api/risk/limits` | Creates or updates risk limits. |

Important request/query fields:

- `scope_type`
- `scope_id`
- optional `org_id`
- limits such as `max_position_size`, `max_daily_loss`, `max_notional_per_order`, `max_daily_notional`, `max_open_orders`, `max_leverage`
- operational controls such as `kill_switch` and `is_paused`

#### Reports and audit

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/reports/trades` | Trade report in JSON form. |
| `GET` | `/api/reports/trades.csv` | Trade report as CSV download. |
| `GET` | `/api/audit/events` | Audit event feed. |
| `GET` | `/api/orders/{order_id}/lifecycle` | Full order lifecycle view. |

#### Organizations / multi-tenant controls

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/orgs` | Creates an organization and makes caller admin. |
| `GET` | `/api/orgs` | Lists organizations for current user. |
| `GET` | `/api/orgs/{org_id}/members` | Lists org members. |
| `POST` | `/api/orgs/{org_id}/members` | Adds or upserts an org member. |
| `PUT` | `/api/orgs/{org_id}/members/{member_id}` | Changes member role. |
| `DELETE` | `/api/orgs/{org_id}/members/{member_id}` | Removes member. |

Important request models:

- `CreateOrgRequest`
  - `name`
- `AddMemberRequest`
  - `user_id` or `email`
  - `role`
- `UpdateMemberRequest`
  - `role`

#### Research

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/monte-carlo` | Create Monte Carlo simulation. |
| `GET` | `/api/monte-carlo/{id}` | Get one simulation. |
| `GET` | `/api/monte-carlo/bot/{bot_id}` | List simulations for a bot. |
| `POST` | `/api/backtests` | Create a backtest. |
| `GET` | `/api/backtests/{id}` | Get one backtest. |
| `GET` | `/api/backtests/bot/{bot_id}` | List backtests for a bot. |

#### Broker integration helpers

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/brokers` | Supported centralized and on-chain brokers. |
| `GET` | `/api/brokers/symbols` | Broker symbol discovery. |
| `GET` | `/api/brokers/onchain/symbols` | On-chain trading symbol discovery. |
| `GET` | `/api/brokers/market-data` | Market data for broker + symbol. |
| `POST` | `/api/brokers/leverage` | Sets leverage on supported brokers. |
| `GET` | `/api/brokers/positions` | Reads current positions. |

#### On-chain history and analytics

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/solana/history` | Authenticated Solana usage/swap history. |
| `GET` | `/api/solana/analytics` | Solana analytics summary. |
| `GET` | `/api/evm/history` | Authenticated EVM usage/swap history. |
| `GET` | `/api/evm/analytics` | EVM analytics summary. |

#### Tier and lead insights

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/tier/usage` | Current usage against tier quota. |
| `GET` | `/api/leads/me` | Lead score for current user. |
| `GET` | `/api/leads/top` | Hot leads list. |

#### Strategy automation

##### Limit orders

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/limit-orders` | Create limit order config. |
| `GET` | `/api/limit-orders` | List limit orders. |
| `GET` | `/api/limit-orders/{id}` | Get limit order. |
| `PUT` | `/api/limit-orders/{id}` | Update limit order. |
| `DELETE` | `/api/limit-orders/{id}` | Delete limit order. |

##### DCA

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/dca` | Create DCA strategy. |
| `GET` | `/api/dca` | List DCA strategies. |
| `GET` | `/api/dca/{id}` | Get DCA strategy. |
| `PUT` | `/api/dca/{id}` | Update DCA strategy. |
| `DELETE` | `/api/dca/{id}` | Delete DCA strategy. |

##### Portfolio

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/portfolio` | Portfolio summary. |
| `POST` | `/api/portfolio/sync` | Sync portfolio sources and holdings. |
| `POST` | `/api/portfolio/sources` | Add portfolio source. |
| `GET` | `/api/portfolio/holdings` | Holdings list. |
| `POST` | `/api/portfolio/onchain/investments` | Add on-chain investment record. |
| `GET` | `/api/portfolio/onchain/investments` | List on-chain investments. |

##### Copy trading

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/copy-trading` | Create copy-trading config. |
| `GET` | `/api/copy-trading` | List copy-trading configs. |
| `GET` | `/api/copy-trading/sources` | List available public copy-trading sources. |
| `POST` | `/api/copy-trading/sources/{source_bot_id}/follow` | Follow a public source. |
| `GET` | `/api/copy-trading/{id}` | Get config. |
| `PUT` | `/api/copy-trading/{id}` | Update config. |
| `DELETE` | `/api/copy-trading/{id}` | Delete config. |

##### Sniper

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/sniper` | Create sniper config. |
| `GET` | `/api/sniper` | List sniper configs. |
| `GET` | `/api/sniper/{id}` | Get sniper config. |
| `PUT` | `/api/sniper/{id}` | Update sniper config. |
| `DELETE` | `/api/sniper/{id}` | Delete sniper config. |

### Productized API Routes

These routes are especially important for third-party implementation because they are the cleanest monetizable API surface.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/products/keys` | Creates a product API key (max 20 active per user). |
| `GET` | `/api/products/keys` | Lists the caller's active product API keys. |
| `DELETE` | `/api/products/keys/{key_id}` | Revokes one of the caller's product API keys. |
| `GET` | `/api/products/credits` | Reads current credit wallet state. |
| `POST` | `/api/products/credits/purchase` | Purchase/top-up endpoint placeholder; currently disabled for direct top-up. |
| `POST` | `/api/products/dex/evm/quote` | Product EVM quote API. |
| `POST` | `/api/products/dex/solana/quote` | Product Solana quote API. |
| `GET` | `/api/products/portfolio/summary` | Product portfolio summary API. |
| `POST` | `/api/products/portfolio/sync` | Product portfolio sync API. |
| `POST` | `/api/products/research/monte-carlo` | Product Monte Carlo API. |
| `GET` | `/api/products/research/monte-carlo/{id}` | Read simulation by id. |
| `GET` | `/api/products/research/monte-carlo/bot/{bot_id}` | Read bot simulations. |
| `POST` | `/api/products/research/backtests` | Product backtest API. |
| `GET` | `/api/products/research/backtests/{id}` | Read backtest by id. |
| `GET` | `/api/products/research/backtests/bot/{bot_id}` | Read bot backtests. |

Product IDs in the current implementation:

- `dex_aggregator`
- `portfolio_management`
- `backtest_monte_carlo`

The catalog route also reports:

- `usd_per_credit`
- `credits_per_call`
- which routes belong to each product

## 5.2 gRPC and gRPC-Web

The core service also exposes gRPC on a separate port.

Service: `epochalquant.bot.BotService`

Methods:

| RPC | Purpose |
|---|---|
| `Health` | Authenticated health check for gRPC clients. |
| `ListBots` | Lists bots for the authenticated user. |
| `StartBot` | Starts a bot after ownership and tier checks. |
| `StopBot` | Stops a bot after ownership checks. |
| `ListBrokers` | Returns broker metadata. |
| `GetDashboardSnapshot` | Combined bot list + broker list + aggregate stats. |
| `StreamBotEvents` | Streams events for a single owned bot. |
| `Proxy` | Authenticated HTTP proxy into the core REST API. |

When to recommend gRPC:

- browser app wants gRPC-web
- typed client generation matters
- implementer wants a single `Proxy` RPC instead of modeling many REST calls

When not to recommend it:

- simple public integrations
- plain server-side HTTP clients
- public documentation consumers who only need quote/product APIs

## 5.3 GraphQL

The core backend exposes:

- `GET/POST /graphql`
- subscriptions at `/graphql/ws`

### Query root

Current GraphQL queries:

- `bot(id)`
- `userBots(userId)`
- `activeBots`
- `health`
- `availableIndicators`

### Mutation root

Current GraphQL mutations:

- `startBot(id)`
- `stopBot(id)`

### Subscription root

Current GraphQL subscriptions:

- `botUpdates(botId)`
- `marketUpdates(symbol)`
- `allUpdates`

When an implementer asks whether GraphQL covers everything, the correct answer is no. The GraphQL surface is useful, but narrower than the REST API.

## 5.4 WebSockets

Current core WebSocket routes:

| Path | Purpose |
|---|---|
| `/ws/{bot_id}` | Authenticated bot-specific event stream. |
| `/ws/public-copy/{bot_id}` | Public copy-trading source stream. |
| `/ws/market-data` | Public market-data stream. |

Use WebSockets when the implementer needs:

- live bot telemetry
- live trade or signal updates
- market updates without polling

## 5.5 Agent Service

The standalone AI agent service exposes:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness check. |
| `POST` | `/chat` | Chat completion-style endpoint. |

Request body:

```json
{
  "message": "Explain how to create a bot"
}
```

Response body:

```json
{
  "reply": "..."
}
```

This service is intentionally small. It wraps a `ChatAgent` initialized from environment-configured LLM providers.

## 5.6 Frontend Backend / BFF

The frontend backend is important because it is the public-facing application server.

It does three things:

1. serves frontend assets
2. proxies most core trading APIs
3. adds application-specific APIs not present in the core service

### BFF routes that mirror the core service

These routes mostly proxy through to the core trading backend and keep the same path shape:

- `/api/bots*`
- `/api/trading*`
- `/api/monte-carlo*`
- `/api/backtests*`
- `/api/brokers*`
- `/api/portfolio*`
- `/api/credentials*`
- `/api/risk/limits`
- `/api/reports/trades*`
- `/api/audit/events`
- `/api/orders/{order_id}/lifecycle`
- `/api/orgs*`
- `/api/copy-trading*`
- `/api/sniper*`
- `/api/public/*`
- `/api/solana/*`
- `/api/evm/*`
- `/api/fees`
- `/api/tiers`
- `/api/tier/usage`
- `/api/products/*`

For an external implementer, this means the BFF can often be treated as the main HTTP entrypoint.

### BFF-specific identity routes

These exist on the frontend backend and are not defined in the core trading router:

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/auth/login` | Frontend-side login flow. |
| `POST` | `/api/auth/refresh` | Refreshes session/access token. |
| `POST` | `/api/auth/logout` | Logout. |
| `POST` | `/api/auth/password-reset/request` | Start password reset flow. |
| `POST` | `/api/auth/password-reset/confirm` | Complete password reset. |
| `GET` | `/api/auth/confirm/{token}` | Email/account confirmation. |
| `GET/redirect` | OAuth-related routes under `/api/auth/google/*` and `/api/auth/x/*` | OAuth login flows. |

### BFF-specific user/app routes

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/users/me` | Current user profile via frontend app layer. |
| `GET` | `/api/users/me/export` | User data export. |
| `POST` | `/api/trial/activate` | Trial activation. |
| `GET` | `/api/notifications/preferences` | Notification settings. |
| `POST` | `/api/notifications/preferences` | Update notification settings. |
| `GET` | `/api/notifications/history` | Notification history. |
| `POST` | `/api/notifications/test` | Send test notification. |
| `GET` | `/api/notifications/incidents` | Incident notifications feed. |
| `POST` | `/api/log` | Frontend log ingestion. |
| `POST` | `/api/agent/chat` | BFF wrapper around the standalone agent service. |

### BFF content and growth routes

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/blog/posts` | Public blog listing. |
| `POST` | `/api/newsletter/subscribe` | Newsletter signup. |
| `POST` | `/api/newsletter/unsubscribe` | Newsletter unsubscribe. |
| `POST` | `/api/freebies/send` | Delivers freebies/lead magnet content. |
| `POST` | `/api/email/abandoned-cart` | Abandoned-cart email event route. |

### BFF affiliate, reseller, marketplace, wallet routes

These are app-level routes that appear to live only in the frontend backend.

| Prefix | Purpose |
|---|---|
| `/api/affiliate/*` | Affiliate registration and on-chain affiliate flows. |
| `/api/reseller/*` | Reseller registration, quotes, checkout, performance, whitelist, and sales operations. |
| `/api/marketplace/*` | Strategy marketplace CRUD, copy, ratings, and "my copies". |
| `/api/config/referral` | Referral configuration lookup. |
| `/api/wallet/link` | Links wallet identity. |
| `/api/wallet/me` | Wallet profile/readback. |

### BFF admin routes

The frontend backend exposes an admin namespace:

- `/api/vault-9f3c7b/*`

This namespace contains:

- admin blog management
- coupons
- campaigns
- business metrics
- user admin actions
- user bots admin actions
- user audit actions
- DB diagnostics
- hot leads
- affiliate whitelist management
- reseller admin operations

This is not a public third-party integration surface. Treat it as internal/admin only.

## 6. Important Payload Shapes

When an implementer asks "what does the request body look like?", use the following high-value examples.

### Business request

```json
{
  "org_name": "Acme Capital",
  "contact_name": "Jane Doe",
  "contact_email": "jane@example.com",
  "contact_role": "CTO",
  "deployment": "hosted",
  "volume_estimate": "1000000+/month",
  "notes": "Need multi-user access and risk controls"
}
```

### Agent chat

```json
{
  "message": "How do I integrate the portfolio API?"
}
```

### Create credential

```json
{
  "org_id": "optional-org-uuid",
  "broker": "binance_spot",
  "label": "Main Binance",
  "api_key": "xxx",
  "secret_key": "yyy",
  "passphrase": null
}
```

### Upsert risk limits

```json
{
  "org_id": null,
  "scope_type": "bot",
  "scope_id": "bot-uuid",
  "max_position_size": "1000",
  "max_daily_loss": "250",
  "max_notional_per_order": "500",
  "max_daily_notional": "10000",
  "max_open_orders": 5,
  "max_leverage": 3,
  "allowed_margin_types": ["isolated"],
  "kill_switch": false,
  "is_paused": false
}
```

### Public EVM quote

```json
{
  "chain": "base",
  "from_token": "WETH",
  "to_token": "USDC",
  "amount": "0.5",
  "slippage": 0.5,
  "wallet_address": "0xabc..."
}
```

### Public Solana quote

```json
{
  "from_token": "SOL",
  "to_token": "USDC",
  "amount": "1.25",
  "slippage": 0.5,
  "wallet_address": "wallet..."
}
```

## 7. Recommended Integration Playbooks

When an AI agent is helping a developer, these are the default recommendations.

### Playbook A: Build a public quote widget

Use:

- `GET /api/public/tokens`
- `GET /api/public/prices`
- `POST /api/public/quote`
- `POST /api/public/estimate`

Why:

- no login required
- lightweight
- suitable for landing pages and demos

### Playbook B: Build a trading dashboard

Use:

- `POST /api/auth/login`
- `GET /api/users/me`
- `GET /api/bots`
- `POST /api/bots`
- `POST /api/bots/{id}/start`
- `GET /api/bots/{id}/performance`
- `GET /api/trading/history/{bot_id}`
- `/ws/{bot_id}` or GraphQL subscription for live updates

### Playbook C: Sell API access to third parties

Use:

- `GET /api/products/catalog`
- `POST /api/products/keys`
- `GET /api/products/credits`
- product routes under `/api/products/*`

Why:

- this is the most explicitly commercial API surface
- supports API-key-based consumption
- credits are already modeled in the platform

### Playbook D: Build an org-admin console

Use:

- `POST /api/orgs`
- `GET /api/orgs`
- `GET /api/orgs/{org_id}/members`
- `POST /api/orgs/{org_id}/members`
- `PUT /api/orgs/{org_id}/members/{member_id}`
- `GET/POST /api/risk/limits`
- `GET/POST /api/credentials`

### Playbook E: Add AI assistant help inside a client app

Use:

- `POST /api/agent/chat` through the BFF

Use direct `/chat` only if the integrator intentionally bypasses the frontend backend.

## 8. What the AI Agent Should Say About Stability

When answering third-party implementation questions, the AI agent should explain the surfaces like this:

1. Stable-enough public/integration surfaces
   - `/api/public/*`
   - `/api/products/*`
   - `/api/agent/chat`
   - BFF `/api/auth/*` and `/api/users/me` for app integration

2. Internal platform surfaces
   - core admin routes
   - `/api/internal/*`
   - `/api/vault-9f3c7b/*`

3. Mixed/internal-but-usable surfaces
   - core trading routes such as `/api/bots`, `/api/trading`, `/api/portfolio`
   - safe for app integration, but generally best consumed through the BFF unless a service-to-service integration needs the core directly

## 9. Known Gaps and Honest Caveats

The AI agent should not overclaim.

Important implementation caveats from the current code:

1. Some quote/swap endpoints are scaffolded and currently return placeholder-style amounts or synthetic status values.
   - Example: current Solana/EVM quote and execution handlers return generated ids and simple mock-like values.

2. GraphQL does not cover the full REST feature set.

3. The frontend backend contains more app/business routes than the core trading service.

4. Product credit purchase is intentionally disabled for direct top-up in the current product API route.
   - The route returns an error explaining credits are expected to be added by verified billing/webhook processing.

5. Several frontend pages reference broader app routes than the core trading router alone exposes.
   - This is another reason external app integrations should usually target the frontend backend.

## 10. Short Answer Templates for the AI Agent

If someone asks:

### "How do I integrate EpochalQuant quickly?"

Answer:

"Use the frontend backend `/api/*` surface unless you specifically need the underlying trading service. For public/demo data use `/api/public/*`. For commercial API consumption use `/api/products/*`. For authenticated app flows use `/api/auth/*` plus `/api/users/me`, `/api/bots`, and related routes."

### "How do I get an API key?"

Answer:

"Create a user session first, then call `POST /api/products/keys`. Use the returned key with the product routes under `/api/products/*`. Track remaining credits through `GET /api/products/credits`."

### "How do I build a bot-management UI?"

Answer:

"Authenticate with `/api/auth/login`, then implement `/api/bots`, `/api/bots/{id}`, `/api/bots/{id}/start`, `/api/bots/{id}/stop`, `/api/bots/{id}/performance`, and `/api/trading/history/{bot_id}`. Add `/ws/{bot_id}` or GraphQL subscriptions for live updates."

### "How do I add AI support chat?"

Answer:

"Use `POST /api/agent/chat` on the frontend backend. It wraps the standalone agent service and is the simplest integration point for app-facing chat."

## 11. Final Recommendation for External Implementers

If the implementer only needs one recommendation, give them this:

1. Use the frontend backend as the primary public integration surface.
2. Use `/api/public/*` for anonymous market/quote features.
3. Use `/api/products/*` for external API monetization and API-key access.
4. Use `/api/bots`, `/api/trading`, `/api/portfolio`, `/api/orgs`, and `/api/risk/limits` for authenticated trading-platform features.
5. Use `/api/agent/chat` for chat/assistant experiences.

That is the cleanest mental model of the current EpochalQuant implementation.
