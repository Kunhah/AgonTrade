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
| Master key custody | **WEAK** — single global `MASTER_ENCRYPTION_KEY` env var, no KMS, no per-tenant keys, no rotation path. Key-length log **removed** | Move to KMS-backed envelope encryption + per-tenant data keys + `key_version` column (pre-scale milestone) |
| DB transit TLS | **FIXED + verified** — `DATABASE_SSLMODE` honored in both pools; verified locally with `verify-full` (wrong CA correctly rejected). Setup recipe in `docs/POSTGRES_TLS.md` | Replicate the recipe in dokploy (gen certs, enable PG `ssl=on`, set the 2 env vars) |
| Reveal-secret pattern | Returns decrypted secrets to the client to pre-fill an edit form | Make credentials write-only; never return plaintext |
| Argon2id on the encrypt/decrypt hot path | Works, but a self-inflicted DoS vector | Switch data-key derivation to HKDF-SHA256 (master key is high-entropy) |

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
| Crypto tier expiry/renewal | **MISSING** — one-time crypto payment has no recurring/expiry mechanism | Decide policy + implement expiry |
| Stripe revoke depends on subscription `user_email` metadata | Legacy/dashboard-created subs skip downgrade | Add fallback to Stripe customer-email lookup |

## 3. Observability

- 5xx responses now logged with method+path+status (bot router middleware). **FIXED.**
- Recommend extending: structured request logging + error reporting (Sentry-class) before production incident response.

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
