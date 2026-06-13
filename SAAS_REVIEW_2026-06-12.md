# EpochalQuant — Full SaaS Review (Security · Correctness · Commercial Readiness · Architecture)

**Date:** 2026-06-12 · **Branch:** main · **Scope:** EpochalQuant_Bot, EpochalQuant_Frontend, EpochalQuant_Arbitrage, root infra (compose/.env/aws/k8s/terraform). Substantial uncommitted work was included.

## 1. Executive Summary

The platform's core engineering is unusually honest and the riskiest money/security primitives (crypto envelope encryption, per-tenant DEKs, webhook HMAC/idempotency, server-enforced risk gate, paper-first defaults, conservative walk-forward verdicts) are sound and well-tested. However, there is **one launch-stopping critical**: the internal tier-mirror endpoint `POST /api/internal/users/subscription-tier` is guarded only by `INTERNAL_SYNC_SECRET`, which defaults to a **publicly-committed constant** and is unset in `.env`, while the backend host is routed to the public internet with no path filter — so anyone who reads the repo can grant themselves (or anyone) Enterprise tier for free. **Fix the `INTERNAL_SYNC_SECRET` default + exposure before charging a single customer.** Beyond that, the new (uncommitted) marketplace-monetization and the two newly live-wired trading overlays (Drawdown-Shield trend gate, funding-fade live) carry the bulk of the high-severity fund-safety and paywall-bypass risk and must not ship live as-is.

## 2. Ship-Blockers (Critical + High)

| Severity | Area | Title | File | Fix |
|---|---|---|---|---|
| **CRITICAL** | Deploy/Billing | `INTERNAL_SYNC_SECRET` defaults to a public constant + endpoint is internet-routed → free arbitrary tier grant (up to Enterprise) | `docker-compose.dokploy.yml:41,148`; `EpochalQuant_Bot/src/api/users.rs:1388-1432`; `dokploy/backend.compose.yml:118` | Make both compose defaults fail-closed (`${INTERNAL_SYNC_SECRET:?...}`), set a strong random value in deploy secrets, rotate the leaked default, and block `/api/internal/*` at the public Traefik edge |
| **HIGH** | Security (Frontend) | Paid marketplace strategies leak full `config_json` to any viewer → paywall fully bypassable | `EpochalQuant_Frontend/backend/src/marketplace.rs:584-594, 1255-1267` | Redact `config_json` in `get_strategy_for_viewer`/`list_strategies` unless viewer is author or confirmed buyer; use a listing DTO + `#[serde(skip)]` |
| **HIGH** | Security (Arbitrage) | JWT `token_use` never checked → 30-day refresh tokens authenticate to every arbitrage endpoint (incl. credentials, live trading) | `EpochalQuant_Arbitrage/security/auth.rs:85-116` | Deserialize `token_use` and reject anything ≠ `access`; add regression test |
| **HIGH** | Security (Infra) | Root `.env` holds a full set of live secrets in plaintext (MASTER_ENCRYPTION_KEY, JWT keys, Stripe live key in a comment, GitHub PAT, Cloudflare tunnel token, 2 real admin passwords) | `/home/kunhah/Code/EpochalQuant/.env:22-406` | Treat all as compromised and rotate out-of-band; delete the `sk_live_` comment (line 178); source from deploy secret store, keep a secrets-free `.env.example` |
| **HIGH** | Correctness (Bot exec) | Trend-gate in-cash flag is in-memory only → restart/rebalance defaults to "cash" and re-buys an already-held position (position doubling) | `EpochalQuant_Bot/src/trading/engine.rs:185, 1290-1326` | Persist gate state or derive `in_cash` from the live broker position on startup/reconcile; net Enter against existing position |
| **HIGH** | Correctness (Bot exec) | Trend-gate Exit is a no-op for leveraged/perp positions but still flips the flag → leveraged long never closed | `EpochalQuant_Bot/src/trading/execution.rs:1333-1357`; `engine.rs:1307-1319` | Reject `trend_filter_ma_bars` on non-spot/leveraged bots, or implement perp flatten (`flatten_perp_for_symbol`) in the exit path; only flip flag on confirmed flat |
| **HIGH** | Correctness (Bot exec) | Funding-fade live perp orders bypass ALL server-enforced risk gates (incl. kill-switch) and failed-trade logging | `EpochalQuant_Bot/src/trading/execution.rs:934-1115` | Route `place_perp_market_for_symbol`/`flatten_perp_for_symbol` through `check_pre_trade` + aggregate/correlation exposure + `record_failed_trade` before submitting |
| **HIGH** | Correctness (Arbitrage) | `evaluate_exits` marks position Closed in DB/memory *before* leg unwind → failed/one-leg close leaves permanent naked perp exposure | `EpochalQuant_Arbitrage/src/carry_position.rs:418-426, 700-739` | Separate "unwinding" from "closed"; only mark closed when both legs confirmed flat; keep retryable + show residual exposure |
| **HIGH** | Correctness (Frontend billing) | No refund/chargeback reversal for marketplace sales → creator stays paid, buyer keeps the strategy (fund loss, collusion-exploitable) | `EpochalQuant_Frontend/backend/src/billing_provider.rs:551-600`; `marketplace.rs:1156-1240`; `stripe_payment.rs:1412-1430` | Add a marketplace refund path: set `status='refunded'`, offset `creator_earnings`, deactivate the copy; exclude refunded sales from payout `lifetime_cents` |
| **HIGH** | Correctness (Frontend billing) | Refund of a one-off marketplace purchase is mis-classified as a subscription full-refund → wrongly downgrades buyer's real subscription to free | `EpochalQuant_Frontend/backend/src/billing_provider.rs:551-599`; `stripe_payment.rs:1412-1430` | Tag marketplace charges (`checkout_kind`) and short-circuit subscription downgrade; only downgrade for actual subscription charges |
| **HIGH** | Commercial (Billing) | Pricing page advertises 2–3× higher bot/backtest/volume limits than the server enforces (false advertising / chargeback risk) | `EpochalQuant_Frontend/frontend/src/i18n.rs:869-905` vs `EpochalQuant_Bot/src/security/auth.rs:238-312`, `src/api/trading.rs:998-1008` | Make one `TierLimits` the single source of truth; drive the pricing page (and `/api/tiers`) from it, or raise enforced limits to match |
| **HIGH** | Deploy/Security | Postgres runs with trivial password `postgres` and no transit TLS; `DATABASE_SSLMODE` present in `.env` but never wired into containers | `docker-compose.dokploy.yml:42,110,240,277`; `EpochalQuant_Arbitrage/database/postgres.rs` | Set a strong `POSTGRES_PASSWORD`; pass `DATABASE_SSLMODE`/`DATABASE_SSL_ROOT_CERT` into every service env + mount CA; add SSL handling to the arbitrage pool |
| **HIGH** | Architecture | Three independent code paths CREATE/migrate shared `public.users`; crypto-tier expiry split across `tier_expires_at` (Bot) vs `subscription_expires_at` (Frontend) → entitlement drift | `EpochalQuant_Bot/src/database/mod.rs:233`; `EpochalQuant_Frontend/backend/src/auth.rs:3068`; `EpochalQuant_Arbitrage/database/postgres.rs:317` | Establish single schema ownership for `public.users` (migrations crate); document the cross-repo column contract; reconcile the two expiry columns |
| **HIGH** | Architecture | `EpochalQuant_Arbitrage` is a production service (fund-moving, shares master key) that is entirely UNTRACKED — no git, no submodule, no remote | `EpochalQuant_Arbitrage/` (`?? EpochalQuant_Arbitrage/`) | Initialize as its own repo + remote and register as a submodule (or commit it); unreviewable + one `rm -rf` from total loss until then |

## 3. Should-Fix (Medium)

**Security**
- Postgres TLS not enforced by default — unset `DATABASE_SSLMODE` falls through to sqlx `prefer` (silent plaintext); default to `Require`/fail-closed in prod. `EpochalQuant_Bot/src/database/mod.rs:50-56`.
- `GET /accounts/:id` returns decrypted exchange api_key/secret/passphrase in plaintext over HTTP via the verbatim proxy; endpoint is unused by runtime/UI — remove or make write-only/masked. `EpochalQuant_Arbitrage/src/api.rs:218-234`.
- Bot REST/GraphQL router uses `CorsLayer::permissive()`, ignoring the `ALLOWED_ORIGINS` allowlist the gRPC path enforces (bounded today by no allow-credentials + SameSite cookies). `EpochalQuant_Bot/src/bin/main.rs:277`, `src/api/mod.rs:1033`.
- Bot HTTP/gRPC ports `5000/5001` published on host `0.0.0.0`, bypassing the Traefik TLS/rate-limit edge. `docker-compose.dokploy.yml:150-152, 181-183`.
- Arbitrage container runs as root with no resource limits and sits on `dokploy-network`. `EpochalQuant_Arbitrage/Dockerfile:15-33`.

**Correctness (trading)**
- Trend-gate flips the in-cash flag even when the order errored → silent missed entry / stuck holding, never retried. `engine.rs:1295-1319`.
- Funding-fade live state is read-modify-write on Valkey with no lock/CAS — latent double-order if ticks ever overlap. `engine.rs:1948-2056`; `valkey.rs:429-453`.
- Trend-gate spot exit liquidates the ENTIRE free base balance, unsafe on shared accounts. `execution.rs:1342-1357`.
- Drawdown Shield "vol-target sized, verified end-to-end" claim is not enforced for self-serve API bots — `position_sizing_mode` defaults to `FixedQuantity` (frontend UI does force vol_targeted; non-UI clients don't). `strategy_library.rs:113-138`; `trading_bots.rs:2262-2265`.
- Drawdown Shield backtest enters during the 400-bar MA warmup while the live gate stays flat → backtested return overstated vs live. `research.rs:2724-2783`; `engine.rs:1278-1287`.
- Arbitrage `book()` records target notional, not actual fill → accrual/collateral drift on partial fills. `carry_position.rs:327, 376, 519-526`.
- `min_margin_buffer_pct` (advertised liquidation cushion in CARRY.md) is declared/defaulted but never enforced anywhere. `carry_position.rs:42, 52`.

**Commercial / Billing**
- Marketplace checkout completes on `checkout.session.completed` without checking `payment_status` (matters for async payment methods). `stripe_payment.rs:1243-1270`.
- Not-fully-validated `balanced_growth` preset renders a green "✓ validated" badge under a header claiming all presets survived walk-forward validation (honest caveat is shown on the same card). `strategy_presets.rs:33,90`.
- Marketplace seller-reported monthly return always rendered green (`mp-positive`) even when negative. `marketplace.rs:1294,1004`.
- Billing provider silently defaults to Stripe; if `PADDLE_*` env is unset in prod, payment + marketplace endpoints fail closed (503) — verify Dokploy injects them. `billing_provider.rs:756-789`.
- Dead duplicate `TierLimits` with an unenforced "real bots" cap — no separate live-vs-paper bot limit exists. `EpochalQuant_Bot/src/models/user.rs:40-121`.
- `/api/tiers` exposes stale (≈2×) pricing and a performance-fee model that is globally disabled. `EpochalQuant_Bot/src/api/free_tier.rs:116-234`.

**Architecture**
- Arbitrage has an undocumented hard runtime dependency on Bot/Frontend's `public.users` (fails safe to Free, masking drift). `EpochalQuant_Arbitrage/database/postgres.rs:300-339`.
- ~8,100 lines of dead/duplicate broker + backtest code (`brokers/brokers_other/` + `old_backtest.rs`), not in the module tree — order-signing footgun. `EpochalQuant_Bot/src/`.
- `proto/epochalquant_bot.proto` copied to three locations with no sync mechanism; build.rs files resolve different copies → silent wire-drift hazard.

## 4. Cleanup / Tech-Debt (Low)

- Non-constant-time shared-secret comparisons (`==`/`!=`) on tier/admin/verify checks. `users.rs:1404`, `strategy_verification.rs:110`, `auth.rs:128`.
- Auth/validation rejections return HTTP 200 with an error body instead of 401/403. `EpochalQuant_Bot/src/security/auth.rs:884-982`.
- `strategy_verification` runs `CREATE TABLE/INDEX` DDL on every request — move to startup migration. `strategy_verification.rs:218-237`.
- Paddle webhook has no timestamp-freshness/replay-window check. `paddle_payment.rs:385-417`.
- Dead, uncompiled `security/vault.rs` + `validation.rs` in Arbitrage imply audit/isolation that isn't active. `EpochalQuant_Arbitrage/security/mod.rs:1-9`.
- In-memory arbitrage rate limiter never evicts; per-replica (limits multiply). `rate_limiting.rs:33-61`.
- Funding-fade live `real_notional` becomes 0 when broker omits fill price. `engine.rs:2131-2146`.
- Unused `decrypt_api_key` import after tenant-keys rewrite. `execution.rs:115`.
- Inconsistent Drawdown-Shield drawdown stats across summary/validation/comments (94% vs 95% vs 10/10 vs 100%). `strategy_library.rs:117-135`.
- Arbitrage restart drops in-memory accrued funding for the downtime window. `postgres.rs:69-86`.
- No escalation when arbitrage position-row persist fails after live fills (warn only). `carry_position.rs:681-695`.
- Duplicate paid purchase of one strategy by one buyer can double-credit the creator (no `(strategy,buyer)` dedup). `marketplace.rs:1058-1240`.
- Orphaned `home_backup.rs` with fabricated profit testimonials (unrouted dead code, re-enable hazard). `EpochalQuant_Frontend/frontend/src/pages/home_backup.rs`.
- Crypto verifier `strict_balance_check=false` default (acceptable; hard recipient/amount/replay checks remain) — confirm before exotic tokens. `crypto_payment.rs:1839-1841`.
- Arbitrage built from local source context (`:local`, no registry image); also not in the blue-green `dokploy/` composes. `docker-compose.dokploy.yml`.
- Postgres backup script keys off a fixed container name; Dokploy stack-prefixed names silently break nightly backups with no alert. `scripts/postgres_backup.sh:30-35`.
- Tracked stale cruft (OLD compose files, build logs, error dumps, `*.OLD`, `main_old`, scratch markdown). Root + submodules.

## 5. Dimension Scorecard

| Dimension | Rating | Justification |
|---|---|---|
| **Security** | 🔴 Red | Fundamentals are strong (envelope crypto, DEKs, parameterized SQL, webhook HMAC), but the critical `INTERNAL_SYNC_SECRET` public-default tier-grant plus the plaintext-secrets `.env` and the arbitrage refresh-token confusion are exploitable/serious. |
| **Correctness** | 🟠 Amber | Core financial math, vol-targeting, Sharpe/DD, and walk-forward verdicts are honest and correct; the high-severity bugs are all isolated to the *newly live-wired* trend-gate, funding-fade-live, and cash-and-carry lifecycle paths (none default-on). |
| **Commercial readiness** | 🟠 Amber | Billing/entitlement enforcement is mostly server-side and idempotent, but advertised limits/pricing diverge 2–3× from enforcement and the new marketplace-monetization lacks refund handling — must reconcile before charging. |
| **Architecture** | 🟠 Amber | Bright spots (arbitrage schema isolation, proxy auth gating); dragged down by an unowned shared `public.users` schema across three repos, a wholly untracked production service, triplicated proto, and ~8k lines of dead execution code. |

## 6. Recommended Next 5 Actions (ordered)

1. **Close the critical now:** set `INTERNAL_SYNC_SECRET` fail-closed in both compose files, generate + inject a strong value, rotate the leaked default, and block `/api/internal/*` at the public Traefik edge. (`docker-compose.dokploy.yml:41,148`, `users.rs:1388-1432`)
2. **Rotate every secret in the root `.env`** (master encryption key, JWT keypair, Cloudflare tunnel token, GitHub PAT, Stripe live key, admin passwords) and move production secrets to the deploy secret store; delete the `sk_live_` comment.
3. **Gate the new fund-moving features before any live enablement:** fix the marketplace `config_json` paywall leak + both refund-handling bugs (Frontend), route funding-fade live through the risk gate, and fix the trend-gate restart/leverage/exit bugs (Bot) — or keep these strictly paper/off until fixed.
4. **Reconcile billing to one source of truth:** unify `TierLimits`/volume caps, drive the pricing page + `/api/tiers` from the backend, and verify `PAYMENT_PROVIDER`/`PADDLE_*` are injected in Dokploy.
5. **Fix the architecture ship-blockers:** put `EpochalQuant_Arbitrage` under version control as a submodule, establish single ownership + a documented column contract for `public.users` (and reconcile the two expiry columns), and harden Postgres (strong password + enforced TLS across all services).
