# Compliance Audit Logging — Design & Gap Analysis

> Status: **DESIGN / PLAN** (no code written yet). Created 2026-06-13.
> Scope chosen by owner: Financial/AML + GDPR + Auth/Admin security + Payments/subscription, stored in an **append-only Postgres table**.

> ⚠️ **Not legal advice.** This plan implements the *technical capability* to retain and produce compliance records. The exact obligations (which jurisdictions' AML/MiCA/MSB rules apply, mandatory retention periods, DSAR timelines) depend on where EpochalQuant is incorporated and licensed and **must be confirmed with counsel**. Retention numbers below are common defaults to be ratified, not legal conclusions. See `AUDD_GRANT.md` for the regulatory framing already in-repo.

---

## 1. Key finding: we are not starting from zero

| Service | Existing audit infra | Verdict |
|---|---|---|
| **Bot** (`EpochalQuant_Bot`) | Valkey event bus (`eq:events:bot`) → `audit_archiver` worker → append-only **`event_audit_log`** (`migrations/20260516000013`). Plus `org_audit_events`, `order_lifecycle_events`, `org_api_key_usage`, `pending_orders`, withdrawal-scope audit in `api/funds.rs`. Retention via `organizations.audit_retention_days`. | **Strong.** Financial/AML money-movement events already emitted (`order.executed/failed`, `order.lifecycle_changed`). Mostly needs *semantic enrichment* + a retention carve-out, not new plumbing. |
| **Frontend backend** (`EpochalQuant_Frontend/backend`) | Event-*specific* tables only: `subscription_events`, `auth_sessions`, `user_2fa_challenges`, `notification_deliveries`, `crypto_payments`, `admin_login_approval_requests`. Logging is mostly `println!`/`tracing` to stdout. **No unified audit table.** | **Gap.** Admin mutations, credential reveal/rotate/revoke, and GDPR events are **not persisted** in a queryable, append-only form. This is the bulk of the work. |
| **Arbitrage** (`EpochalQuant_Arbitrage`) | Shared Postgres `arbitrage` schema; EdDSA-authed. | Lower priority; fold into the same `audit_log` once Frontend pattern lands. |

**Design consequence:** Don't bolt a second parallel system onto the Bot. Build the Frontend's missing spine to a **canonical schema**, keep the Bot's `event_audit_log` as the financial source of truth, and provide a **unified compliance read/export view** over both.

---

## 2. Canonical `audit_log` schema (Frontend backend)

Lives in the Frontend backend's Postgres (added to `initialize_auth_schema()` in `backend/src/auth.rs`, mirrored as a migration). Column shape is deliberately compatible with the Bot's `event_audit_log` so a `UNION` view is clean.

```sql
CREATE TABLE IF NOT EXISTS audit_log (
    id                BIGSERIAL PRIMARY KEY,
    occurred_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- WHO (actor)
    actor_user_id     UUID,
    actor_username    TEXT,
    actor_is_admin    BOOLEAN NOT NULL DEFAULT FALSE,
    actor_ip          TEXT,            -- via resolve_client_ip (honors XFF/CF)
    actor_user_agent  TEXT,
    actor_fingerprint TEXT,            -- x-machine-fingerprint where present

    -- WHAT
    category          TEXT NOT NULL,   -- auth | admin | payment | subscription | gdpr | credential | financial
    event_type        TEXT NOT NULL,   -- e.g. login_success, credential_revealed, dsar_export
    severity          TEXT NOT NULL DEFAULT 'info', -- info | warning | critical
    success           BOOLEAN NOT NULL DEFAULT TRUE,

    -- ON WHOM / WHAT (target)
    target_user_id    UUID,
    target_type       TEXT,            -- user | credential | bot | payout | broadcast | payment
    target_id         TEXT,
    target_label      TEXT,            -- username, credential label (never the secret)

    -- DETAIL
    description       TEXT,
    metadata          JSONB NOT NULL DEFAULT '{}'::jsonb,  -- before/after diff, amounts, error_code
    http_status       INTEGER,
    correlation_id    UUID,            -- ties Frontend request → Bot event chain

    -- TAMPER EVIDENCE (optional, see §4)
    prev_hash         TEXT,
    row_hash          TEXT
);

CREATE INDEX audit_log_actor_idx     ON audit_log(actor_user_id, occurred_at DESC);
CREATE INDEX audit_log_target_idx    ON audit_log(target_user_id, occurred_at DESC);
CREATE INDEX audit_log_type_idx      ON audit_log(event_type, occurred_at DESC);
CREATE INDEX audit_log_category_idx  ON audit_log(category, occurred_at DESC);
CREATE INDEX audit_log_time_idx      ON audit_log(occurred_at DESC);
```

**Hard rule for every call site:** never write secrets, full PANs, raw API keys, passwords, or TOTP secrets into `metadata`. Log *that* a secret was revealed/rotated and *which* credential id/label — never the value. A redaction helper enforces this in the writer.

---

## 3. Architecture / write path

```
Frontend handler ──> audit::record(AuditEvent { actor, category, event_type, target, metadata })
                         │
                         ├─ best-effort async insert into audit_log  (never blocks/fails the user request)
                         └─ also emits tracing::info! structured line (observability)

Bot (already): domain event ──> Valkey stream ──> audit_archiver ──> event_audit_log
```

- **New module `backend/src/audit.rs`** (Frontend): `AuditEvent` builder + `record(pool, event)`; pulls actor context (user id, is_admin, IP, UA, fingerprint) from the existing auth extractor + `resolve_client_ip`.
- **Failure mode:** audit insert failures are logged (`tracing::error!`) but do **not** 500 the user action — *except* for a small set of "must-log-or-refuse" critical events (credential reveal, admin tier grant, account deletion) where we log-then-act and treat a log failure as a hard error. This boundary is an owner decision (§8).
- **Middleware option:** an axum `from_fn` layer at the router root can capture every admin (`/api/vault-*`) request automatically (method, path, status, actor, latency). Recommended for admin routes so we get blanket coverage without touching every handler; explicit `audit::record` calls add the rich domain detail (before/after diffs) on top.
- **Correlation:** generate/propagate a `correlation_id` per request and pass it to the Bot when the Frontend triggers bot actions, so an investigator can follow `login → start bot → order.executed` across both tables.

---

## 4. Append-only / tamper-evidence enforcement

Append-only is a property we must *enforce*, not just intend:

1. **DB privileges:** the app's runtime Postgres role gets `INSERT, SELECT` on `audit_log` only — **no `UPDATE`/`DELETE`**. (Requires a role split; see §8 — currently the app likely runs as owner.)
2. **Guard trigger:** `BEFORE UPDATE OR DELETE ON audit_log` → `RAISE EXCEPTION`. Cheap belt-and-suspenders even if privileges regress.
3. **Hash chain (optional, recommended for AML):** `row_hash = sha256(prev_hash || canonical(row))`. Lets us *prove* no row was altered/removed after the fact. Adds a small serialization cost on write (single-writer or advisory-lock the chain head).
4. **Retention carve-out:** the Bot's `audit_retention_days` (min 7d) is an *operational* TTL and must **not** apply to compliance records. Compliance `audit_log` rows are retained per the §5 matrix (years), pruned only by a separate, slow, audited job.

---

## 5. Retention matrix (to ratify with counsel)

| Category | Common default | Driver |
|---|---|---|
| Financial / AML (orders, money movement, withdrawal-scope, payouts) | **5 years** after relationship ends | BSA/FinCEN (US), EU AMLD, MiCA |
| Payments / subscription / tax | **6–7 years** | Tax/accounting statutes |
| Auth & admin security | **1–2 years** (longer if incident) | Security best practice / breach forensics |
| GDPR data-access & DSAR records | duration of need + proof window | GDPR Art. 5(2) accountability vs. storage limitation |

> GDPR tension: audit logs themselves contain personal data. Justify under **legal obligation / legitimate interest**, document it in the privacy policy, and ensure the DSAR-deletion flow (§6) tombstones the user but *preserves* legally-required AML records (pseudonymize rather than delete).

---

## 6. Event catalog — what to wire, by regime

Sources below are the concrete handlers found in the codebase map. ✅ = already has *some* persistence; 🔴 = currently stdout/none.

### Auth & admin security (Frontend `backend/src/contexts/identity/presentation.rs`, `main.rs`)
- 🔴 `login_success` / `login_failure` (with cause) — `login_handler` (~:41–133)
- 🔴 `logout` — `logout_handler` (~:193)
- 🔴 `register` — `register_handler` (~:221) *(consent already captured in `users` columns ✅)*
- 🔴 `password_reset_request` / `password_reset_confirm` (~:352–385)
- 🔴 `totp_enrolled` / `totp_disabled` (~:482–530); `2fa_code_issued` ✅ (`user_2fa_challenges`)
- ✅/🔴 `admin_login_approval_*` — table exists; add `audit_log` mirror
- 🔴 **Admin mutations** — `admin_update_user_handler` (tier/role/active changes, with before/after), `admin_delete_user_handler`, bot CRUD, payout approve/reject, marketplace, affiliate whitelist (`main.rs:3561–3720`, `2490–2610`, etc.). **Highest priority** — privilege actions currently only hit stdout.
- 🔴 `admin_broadcast_sent`, `admin_incident_created` (`notification_service.rs:1936–1961`)

### Credentials / API keys (Frontend `main.rs:4692–4798`)
- 🔴 `credential_created` / `credential_rotated` / **`credential_revealed`** / `credential_revoked`. **`reveal` is the single most important line to audit** — it returns a plaintext exchange secret.

### Payments / subscription
- ✅ `subscription_events` + `crypto_payments` exist. Add thin `audit_log` mirror for: tier change, Stripe/Paddle webhook received, crypto payment confirmed, refund/chargeback (`auth.rs:1761`, `stripe_payment.rs`, `crypto_payment.rs`, `paddle_payment.rs`).

### Financial / AML (Bot — mostly emit-only enrichment)
- ✅ `order.executed` / `order.failed` / `order.lifecycle_changed` (event bus → `event_audit_log`).
- ✅ withdrawal-scope checks (`api/funds.rs:146–212`).
- 🟡 **Enrich**: ensure every money-movement event carries notional/amount, symbol, side, broker, and `correlation_id`; add explicit `withdrawal_requested`/`deposit_requested` semantic events; confirm `subscription.expired` and copy-trade mirroring (`workers/trade_executor.rs`) land in the audit log.

### GDPR (Frontend — net-new surface)
- 🔴 `dsar_export` (no data-export endpoint exists today — must be built)
- 🔴 `account_deletion_requested` / `data_erased` (self-serve deletion path doesn't exist; only admin delete)
- 🔴 `consent_granted` / `consent_withdrawn` (consent captured at signup ✅, but no withdrawal/update flow)
- 🔴 `personal_data_accessed` — at minimum log admin reads of another user's PII (`admin_get_user_handler`)

---

## 7. Implementation phases

- **Phase 0 — Schema + writer (foundation).** `audit_log` table + guard trigger in `initialize_auth_schema()` + migration; `backend/src/audit.rs` module + actor-context extraction; structured tracing mirror. *No behavior change yet.*
- **Phase 1 — Highest-risk wiring (the legally urgent set).** Credential reveal/rotate/revoke; all admin mutations (with before/after diff); auth success/failure/logout/password-reset; payment/subscription mirrors. This closes the AML + admin-security + payments gaps.
- **Phase 2 — Bot enrichment + unification.** ✅ *Shipped:* cross-service read view `compliance_audit_view` (`UNION` of `audit_log` + Bot `event_audit_log`, defensively Frontend-only when the Bot table is absent / schema-drifted), admin **query** (`GET /api/vault-9f3c7b/compliance/audit`) + **CSV export** (`.../compliance/audit/export`) behind the admin layer, and audit-log *access* is itself audited (GDPR data-access). 🔴 *Still open:* `correlation_id` propagation Frontend→Bot; money-movement event enrichment; **retention carve-out** — the Bot prunes `event_audit_log` at `audit_retention_days` (min 7d), so financial rows age out of the view; AML needs ~5yr, which is a Bot-side policy change pending the legal number (§5).
- **Phase 3 — GDPR endpoints.** ✅ *Shipped:* DSAR export enriched (`GET /api/users/me/export` now also returns subscription history, crypto payments, and the user's audit-log rows; emits `dsar_export`); self-serve deletion (`DELETE /api/users/me`) now **anonymises** the auth row (`anonymize_current_user` — PII scrubbed, row kept + `anonymized_at`, sessions revoked) instead of hard-deleting, with a CRITICAL log-or-refuse `account_deletion_requested` *before* acting, so the append-only AML trail stays resolvable; consent endpoint (`POST /api/users/me/consent`) toggles `marketing_consent` and emits `consent_granted`/`consent_withdrawn`. New `users` columns: `marketing_consent`, `marketing_consent_at`, `anonymized_at`. 🔴 *Note:* the Bot's `DELETE /api/users/me` still hard-deletes operational trading data (acceptable — the AML record is the separate append-only audit trail, not the operational account); a Bot-side anonymise option is a possible follow-up.
- **Phase 4 — Hardening.** ✅ *Shipped:* opt-in tamper-evidence **hash chain** (`AUDIT_HASH_CHAIN`, default off; `row_hash = sha256(prev_hash || canonical(row))`, advisory-lock-serialized append, `occurred_at` µs-pinned, sorted-key canonical JSON) + `verify_chain` and admin endpoint `GET /api/vault-9f3c7b/compliance/audit/verify`; **critical-event alerting** (structured `audit_critical` tracing signal on every `severity='critical'` write); **role-split** shipped as ops SQL (`backend/sql/audit_log_role_split.sql`) — must be ops-applied because a table owner bypasses GRANT-based revokes, so enforcement needs a non-owner app role. ✅ admin **UI panel** — `ComplianceAuditPanel` (frontend `src/components/compliance_audit_panel.rs`) on the Vault page: category/source/event-type/limit filters, results table, CSV-export link, and a "Verify hash chain" button, calling `/compliance/audit`, `/export`, `/verify`. Compiles clean on both the wasm/web and ssg builds; still needs a real deploy + visual/click verification in the running dashboard.

---

## 8. Open decisions for the owner

1. **Single table vs. two + view.** Recommended: Frontend `audit_log` + Bot `event_audit_log` + a unified read view. Alternative: one shared `compliance.audit_log` both services write to. (Cross-service single table simplifies AML investigations but couples deploys.)
2. **"Must-log-or-refuse" set.** Which actions should be *blocked* if the audit write fails (vs. best-effort)? Proposed minimum: credential reveal, admin tier grant, account deletion.
3. **Hash chain now or later?** Adds tamper-proofing (good for AML defensibility) at a small write cost. Phase 1 or defer to Phase 4?
4. **Postgres role split.** Are we able to run the app under a role lacking UPDATE/DELETE on `audit_log`? (Needs a DB user change in Dokploy/compose.)
5. **Retention numbers.** Ratify the §5 matrix with counsel before the pruning job ships.

---

## 9. Honesty notes / risks

- "Add a lot of logs" ≠ compliance. Volume without **immutability, retention, and the ability to *produce* records on demand** does not satisfy AML/GDPR. This plan prioritizes those three properties over raw log count.
- The biggest real exposure today is **un-audited admin power** (tier grants, user deletion, credential reveal) — a regulator or breach investigation would ask "who did this and when," and right now the answer lives only in ephemeral stdout. Phase 1 fixes that.
- I am not a lawyer; retention/jurisdiction specifics need legal sign-off. The engineering here is built to be *configurable* so the legal answer can be plugged in without re-architecting.
