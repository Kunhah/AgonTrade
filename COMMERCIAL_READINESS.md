# Commercial Readiness — Open Items

Status snapshot for taking EpochalQuant live commercially. Engineering items
have owners/fixes; the legal/regulatory section is **for counsel, not
engineering** — it gates launch regardless of code state.

_Last updated: 2026-06-02._

---

## 1. Security (custody of customer exchange keys)

Customers store exchange API keys that can move their funds, so this is the
platform's largest liability.

| Item | State | Action |
|------|-------|--------|
| `/api/credentials/{id}/reveal` cross-tenant IDOR | **FIXED** — now requires `require_org_role(Admin)` on the org path | done |
| Withdrawal-scope enforcement on exchange keys | **PARTIAL** — Binance verified (`apiRestrictions`), keys with withdrawals enabled rejected; `WITHDRAWAL_SCOPE_STRICT=true` rejects any unverifiable key | Add per-exchange checks where the API supports it (Bybit `query-api`, …); others stay `Unknown` |
| Master key custody | **STRONG (self-hosted)** — keyring KEK rotation (`MASTER_ENCRYPTION_KEYS` + `kid`) **plus per-tenant envelope encryption**: each user/org has its own Data Encryption Key, wrapped under the KEK, in `tenant_data_keys`. Vault credentials + bot inline keys are encrypted per-tenant (software KMS, no external service — runs on the existing VPS). Runbook in `EpochalQuant_Bot/docs/KEY_ROTATION.md`. | Optional later: external KMS/HSM (a `KekProvider` seam); per-tenant **DEK** rotation tooling; bring webhook signing secrets onto DEKs |
| DB transit TLS | **FIXED + verified** — `DATABASE_SSLMODE` honored in both pools; verified locally with `verify-full` (wrong CA correctly rejected). Setup recipe in `docs/POSTGRES_TLS.md` | Replicate the recipe in dokploy (gen certs, enable PG `ssl=on`, set the 2 env vars) |
| Reveal-secret pattern | **FIXED** — `/api/credentials/{id}/reveal` returns metadata only (`secrets_write_only: true`); secrets are never decrypted to the client. Changing a key requires re-entry via rotate. | done |
| Argon2id on the encrypt/decrypt hot path | **FIXED** — new records derive the data key with HKDF-SHA256 (`KDF_VERSION_HKDF`); Argon2id retained only to decrypt pre-migration records. | done |

An **external security audit** is recommended before holding real customer funds.

**Master key handling (ops, now):** inject `MASTER_ENCRYPTION_KEY` via the
secrets manager only; never bake it into an image, commit it, or log it. The
code no longer logs its length. Restrict who/what can read the runtime env.

## 2. Billing

| Item | State | Action |
|------|-------|--------|
| Crypto payment → tier grant | **FIXED + runtime-verified** — confirmed crypto invoice grants the tier (was: money collected, never granted) | done |
| Stripe path (signature verify, idempotency, grant, revoke on cancel) | **OK — runtime-verified** (grant Basic/Advanced, revoke on cancel) | — |
| Refund → downgrade | **FIXED** — full refund (`charge.refunded`) downgrades to tier 0; partial refunds keep access; warns if no email | done |
| Dispute → downgrade + restore | **FIXED + runtime-verified** — `ChargeDisputeCreated` revokes to tier 0 and stashes the prior tier (`users.restore_tier`); `ChargeDisputeClosed` with status `won` reinstates it. Email from dispute metadata or charge lookup. **Contesting a dispute is still a manual ops task** (submit evidence in Stripe before the deadline or it auto-loses) | done |
| Crypto tier expiry/renewal | **FIXED** — confirmed crypto grants stamp `users.subscription_source='crypto'` + `subscription_expires_at` (30d monthly / 365d annual from `billing_period`); hourly `run_tier_expiry_worker` downgrades lapsed crypto tiers to free and mirrors to the bot. Recurring providers (Stripe/Paddle) are left with NULL expiry and keep their webhook-driven lifecycle | done — renewal = a new crypto payment |
| Stripe revoke depends on subscription `user_email` metadata | Legacy/dashboard-created subs skip downgrade | Add fallback to Stripe customer-email lookup |
| Failed-renewal dunning | **FIXED** — `invoice.payment_failed` starts a grace window (`users.dunning_deadline`, `DUNNING_GRACE_DAYS` default 3); a successful renewal clears it; hourly `run_dunning_worker` downgrades accounts still past-due after the window and mirrors to the bot. Logs a `payment_failed` subscription_event | done — Stripe's own retries run during the grace window |
| TOTP 2FA | **FIXED** — authenticator-app setup/verify/disable endpoints (`/api/users/me/mfa/totp/*`) + login enforcement were already wired; added the setup UI (QR + code) in the profile page | done |

## 3. Observability

- 5xx responses now logged with method+path+status (bot router middleware). **FIXED.**
- **Error tracking — FIXED.** Sentry initialized in the bot `main` (rustls transport, panic integration captures spawned-worker crashes). No-op unless `SENTRY_DSN` is set; `SENTRY_ENVIRONMENT` / `SENTRY_TRACES_SAMPLE_RATE` tune it.
- **Alerting — FIXED.** `alerting` worker pushes to `ALERT_WEBHOOK_URL` (Slack/Discord/generic; logs at error level if unset) for: engine heartbeat stale (`ALERT_DOWNTIME_SECS`), too many failed/unknown order outcomes (`ALERT_FAILURE_THRESHOLD` / `ALERT_FAILURE_WINDOW_MINS`), and orders the reconciler gave up on. Per-rule 30-min cooldown.

## 3b. Execution safety / multi-instance

| Item | State | Action |
|------|-------|--------|
| Duplicate trade execution across replicas | **FIXED (engine path)** — bots are HRW-distributed (`BotDistributor`/`reconcile`), but the ~5-min reconcile window let two replicas transiently share a bot and both trade. Added an atomic per-bot Valkey execution lease (`InstanceMembership::acquire/release_execution_lease`, Lua CAS) gating `process_signal_for_bot`; only the lease holder trades. Lease TTL 45s, locally cached for 10s to keep Valkey load flat. Released on reconcile handoff. Fail-open on Valkey error (override with `EXECUTION_LEASE_STRICT=true`) | done for the kline engine |
| Background workers under multi-instance | **NOT YET LEASED** — DCA scheduler, limit-order evaluator, and copy-leaderboard ingestor run on every replica and would duplicate if scaled | Gate each with the same `acquire_execution_lease` before placing orders, OR keep these workers single-instance, before running >1 replica |
| Graceful shutdown | Workers are `tokio::spawn` with no cancellation; lease TTL (45s) bounds takeover lag on crash | Optional: add cancellation tokens + lease release on SIGTERM for faster handoff |
| Lost/stuck orders after a crash | **FIXED** — a `pending_orders` row is written the instant the venue accepts a live order and resolved once the fill is recorded. The `order_reconciliation` worker re-queries the venue for any row left pending past a 60s grace window: a genuine unrecorded fill is recovered (PnL/counters stay honest), a dead order is recorded FAILED, a still-resting market order is canceled. Gives up after 10 attempts → `abandoned` (alerted). | done |
| Retryable vs permanent submit errors | **FIXED** — `order_errors::classify_broker_error` is 3-way: Permanent (insufficient balance, lot size, bad symbol, auth) → record + stop; RetryableSafe (connection refused / DNS / TLS, request never sent) → bounded resubmit (`ORDER_SUBMIT_MAX_RETRIES`); Ambiguous (timeout / reset / 5xx, may already be live) → never resubmit, recorded `unknown` for reconciliation. Unit-tested. | done |
| Money-path tests | **ADDED** — unit tests for error classification (`order_errors`), order settle/poll/cancel (`settle_money_path_tests` with an in-memory broker), and aggregate/per-symbol exposure risk checks (`risk::exposure`). Still DB-coupled and untested in unit scope: cost-basis recording and full `place_market_order`. | partial |

## 4. Legal / Regulatory — **FOR COUNSEL, BLOCKING**

> **Not legal advice.** This is an engineering hand-off brief: the product
> facts and the questions a qualified lawyer needs, so the review is efficient.
> Engage counsel in each jurisdiction you operate in / market to. These gate
> launch regardless of engineering readiness.

### Product facts to give counsel (so they can scope it)
- **Model**: non-custodial — the platform never holds customer fiat or crypto;
  it stores customers' **exchange API keys** (now enforced trade-only for
  Binance) and places trades on the customer's own exchange account.
- **Fees**: subscription tiers (Stripe + crypto) and a performance-fee model
  (inverted tiered, ~19.9%→2.9%); on-chain performance fee via smart contract
  for some flows.
- **Consent captured today**: `terms_accepted` + `privacy_accepted` +
  `risk_acknowledged` (all required at signup) + email verification.
- **No KYC/AML** collected. **Marketing** shows performance/backtest figures
  (featured leaders, monthly %, Sharpe, drawdown).
- **Jurisdiction signals in the product**: pricing in 10 currency regions
  (USD/BRL/MXN/COP/CLP/PEN/AR/CAD/EUR/AUD) — implies marketing into LATAM, EU,
  CA, AU; confirm the actual target list with counsel.

### Questions / checklist for counsel
- [ ] **Licensing/registration** for trading-on-behalf-for-a-fee in each target
      jurisdiction (money-transmitter / VASP / MiFID investment-services /
      RIA-style). Does non-custodial + customer-held keys change the analysis?
- [ ] **KYC/AML obligations** for the model + jurisdictions; if required, where
      it must sit (signup, payout, both).
- [ ] **ToS, Privacy Policy, Risk Disclosure** drafted/reviewed and wired to the
      existing consent checkboxes (store versioned acceptance — schema already
      has `terms_version`/`privacy_version` fields).
- [ ] **Performance-marketing compliance**: past-performance disclaimers,
      hypothetical/backtested-results disclosures, no implied guarantees.
      *In-app surfaces now exist (pending counsel sign-off on wording):* a
      blocking risk-acknowledgement modal on first bot launch
      (`components/risk_disclosure.rs`, remembered per-browser) and a persistent
      "not financial advice / past performance ≠ future results" banner on the
      dashboard and marketplace (copy-trading already had its own disclaimer).
- [ ] **Data protection**: GDPR/LGPD (EU/BR) etc. — DPA, data residency, DSAR
      process for PII + trading data.
- [ ] **Performance-fee / on-chain fee** structure legality per jurisdiction.

## 5. Production configuration (set these before deploy)

| Env var | Set to | Why |
|---------|--------|-----|
| `DATABASE_SSLMODE` | `verify-full` | enforce Postgres TLS (code warns if unset) |
| `DATABASE_SSL_ROOT_CERT` | path to CA bundle | required for `verify-full` |
| `MASTER_ENCRYPTION_KEY` | from secrets manager | never bake into image / commit / log |
| `WITHDRAWAL_SCOPE_STRICT` | `true` (optional) | reject any key whose trade-only status can't be verified |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | **live** values | injected via deploy env (not in compose) |

## 6. Build / Deploy

- Local image build OOM (16 GiB host) — **FIXED**: Dockerfiles cap
  `CARGO_BUILD_JOBS` (default 4; override `--build-arg CARGO_BUILD_JOBS=N` on
  larger hosts). Verified images build clean (backend + frontend).
- No CI exists. Recommend GitHub Actions to build/push images off the dev machine.
