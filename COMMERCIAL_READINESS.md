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
| `/api/credentials/{id}/reveal` cross-tenant IDOR | **FIXED** — now requires `require_org_role(Admin)` on the org path | done (this branch) |
| Withdrawal-scope enforcement on exchange keys | **MISSING** | On connect, call each exchange's permission API (Binance `apiRestrictions`, etc.) and reject keys with withdrawal enabled |
| Master key custody | **WEAK** — single global `MASTER_ENCRYPTION_KEY` env var, no KMS, no per-tenant keys, no rotation path | Move to KMS-backed envelope encryption + per-tenant data keys + `key_version` column |
| DB transit TLS | **NOT ENFORCED** in code (`database/mod.rs`) — depends on `sslmode` in URL | Force `PgSslMode::VerifyFull` in pool construction |
| Reveal-secret pattern | Returns decrypted secrets to the client to pre-fill an edit form | Make credentials write-only; never return plaintext |
| Argon2id on the encrypt/decrypt hot path | Works, but a self-inflicted DoS vector | Switch data-key derivation to HKDF-SHA256 (master key is high-entropy) |

An **external security audit** is recommended before holding real customer funds.

## 2. Billing

| Item | State | Action |
|------|-------|--------|
| Crypto payment → tier grant | **FIXED** — confirmed crypto invoices now provision the tier (was: money collected, never granted) | done (this branch) |
| Stripe path (signature verify, idempotency, revoke on cancel) | **OK** | — |
| Refund/dispute → downgrade | **MISSING** — `ChargeRefunded`/`ChargeDisputeCreated` only adjust metrics | Downgrade tier on refund/dispute |
| Crypto tier expiry/renewal | **MISSING** — one-time crypto payment has no recurring/expiry mechanism | Decide policy + implement expiry |
| Stripe revoke depends on subscription `user_email` metadata | Legacy/dashboard-created subs skip downgrade | Add fallback to Stripe customer-email lookup |

## 3. Observability

- 5xx responses now logged with method+path+status (bot router middleware). **FIXED.**
- Recommend extending: structured request logging + error reporting (Sentry-class) before production incident response.

## 4. Legal / Regulatory — **FOR COUNSEL, BLOCKING**

> These are not code issues. They gate commercial launch regardless of
> engineering readiness. Engage a lawyer in each operating jurisdiction.

Present today:
- Consent capture at signup: `terms_accepted`, `privacy_accepted`,
  `risk_acknowledged` (all required) + email verification gate.

Open questions for counsel:
- **Licensing**: Does operating a service that trades crypto on customers'
  behalf for a fee require registration/licensing in target jurisdictions?
  (money-transmitter / VASP / MiFID investment-services, etc.) This varies by
  country and by whether the platform ever custodies funds.
- **KYC / AML**: There is **no KYC/AML** in the product. Is it required for the
  model (non-custodial, customer-held exchange keys) and jurisdictions served?
- **Terms of Service & Risk Disclosure**: Is the in-app consent backed by
  reviewed ToS, privacy policy, and a risk-disclosure document? Trading is
  high-risk; disclosures must be explicit and defensible.
- **Marketing claims**: Performance/back-test figures shown in the UI
  (featured leaders, monthly %, Sharpe) may be regulated marketing — review for
  compliance (past-performance disclaimers, etc.).
- **Data residency / GDPR**: Customer PII + financial data handling per region.

## 5. Build / Deploy

- Local image build OOM (16 GiB host) — **FIXED**: Dockerfiles now cap
  `CARGO_BUILD_JOBS` (default 4; override `--build-arg CARGO_BUILD_JOBS=N` on
  larger hosts). Verified a capped release build peaks ~5 GiB.
- No CI exists. Recommend GitHub Actions to build/push images off-developer-machine.
