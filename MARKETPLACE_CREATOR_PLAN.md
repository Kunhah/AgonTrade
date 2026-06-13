# Creator-Economy Marketplace — Implementation Plan

_Last updated 2026-06-11. Goal: turn the existing-but-de-monetized strategy
marketplace into a 3Commas + Cryptohopper-style creator economy, gated by our
honest-validation differentiator._

Decisions locked with the founder:
- **Both copy models** ship — paid config-snapshot **and** live copy from user
  leaders. Staged: snapshot first (revenue, low liability), live mirroring as a
  later phase on the same tables.
- **Strict verification.** Every paid/copyable listing must show the **full
  validation battery computed by our engine** (backtest + rolling walk-forward +
  Monte Carlo + deflated/probabilistic Sharpe + live track record). No
  self-reported numbers on anything sold. This is the point-of-sale honesty edge.

---

## Key finding: the marketplace is ~2/3 built and deliberately switched off

The earlier Bot-only audit missed it: the marketplace lives in the **Frontend
backend**, not the Bot.

**Already exists** (`EpochalQuant_Frontend/backend/src/marketplace.rs` + routes in
`main.rs:1460-1496`):
- Tables `marketplace_strategies`, `marketplace_copies`, `marketplace_ratings`
- Full CRUD + publish + copy + rate + reviews + admin moderation + license terms
- Frontend `frontend/src/pages/marketplace.rs` (1922 lines): publish form,
  discovery grid w/ filters, detail modal, ratings
- Payout rails: `backend/src/payouts.rs` (Stripe Connect + crypto, $50 min) and
  `backend/src/affiliate_commissions.rs` (3-tier split engine)

**Three real gaps** (this is the whole project — not "build a marketplace"):
1. **Monetization hard-stubbed off** — `let price_cents = 0_i64;` overrides the
   accepted price at `marketplace.rs:180, 298, 400`. Everything is free; no money
   reaches creators.
2. **Track record is self-reported**, not engine-verified — the one surface where
   our differentiator matters most doesn't use it.
3. **"Copy" = config snapshot**, not live mirroring (`copy_strategy()`,
   `marketplace.rs:681` clones config JSON into the follower's library).

---

## Confirmed infra: single shared Postgres DB

Both the `frontend` service (Frontend app+backend, owns the marketplace) and the
`backend` service (the Bot, owns validation + live PnL + copy mirroring) connect
to the **same database** `epochalquant`
(`docker-compose.dokploy.yml:40,108` → `postgres:5432/epochalquant`).

**Consequence:** the cross-service seam is a **shared table**, not an HTTP read.
The Bot writes a verification row; the Frontend marketplace reads it directly via
sqlx; the result is visible immediately. The Bot still exposes one internal
endpoint to *trigger* a verification run (it's compute-bound), reusing the
`InternalAdminAccess` pattern.

---

## Phase 0 — The verification seam (foundation; everything depends on it)

Bot side:
- Add an internal endpoint that, for an `author_id` + strategy config, runs and
  returns a **VerificationReport**:
  - backtest — `src/api/backtest.rs`
  - rolling walk-forward per-segment + robustness — `src/walk_forward_kernel.rs`,
    `src/param_search_common.rs`
  - Monte Carlo percentiles (P5/P50/P95) — CUDA MC kernel
  - deflated + probabilistic Sharpe — `src/validation_stats.rs`
  - live track record from `trading_history` / `bot_performance_metrics`, with
    failed trades excluded via `is_failed_status` (`src/trading/trade_recording.rs`)
- **Must use rolling multi-fold WF, not a single split** (lesson from the seed-
  catalog pull — a single flattering split re-introduces the dishonesty we removed).
- Persist a **`strategy_verification`** row: `author_id`, `config_hash`,
  `verified_at`, `inputs_hash`, full battery JSON, `verdict` (live | validated |
  failed). Trust anchor — the marketplace never trusts client-supplied numbers.

Frontend marketplace reads `strategy_verification` directly (shared DB).

---

## Phase 1 — Monetize the existing marketplace (paid snapshot) · ~1–2 wks · LOW liability

1. **Un-stub pricing** — remove `let price_cents = 0_i64;` at
   `marketplace.rs:180, 298, 400`; honor the request price with bounds validation.
2. **Checkout on copy** — in `marketplace_copy_handler` (`main.rs:3257`), if
   `price_cents > 0`, route through existing billing (Stripe + crypto) before
   creating the `marketplace_copies` row.
3. **Creator earnings ledger** — new table `creator_earnings` (credit = price −
   platform take-rate); reuse the split logic in `affiliate_commissions.rs`.
4. **Creator payouts** — extend `PrincipalType` (`payouts.rs:13`) with `Creator`;
   the Stripe-Connect + crypto withdrawal flow ($50 min) works as-is.

Outcome: a working paid marketplace with creator payouts. Revenue, low liability.

---

## Phase 2 — Verified track record on every listing · ~1–2 wks · the differentiator

1. **Gate paid listings** on a fresh `strategy_verification` record (Phase 0) —
   no self-reported numbers on anything sold.
2. **Replace** the optional self-reported metrics in `Strategy`
   (`marketplace.rs:31-34`) with the engine-computed battery.
3. **Frontend "Verification" panel** in the detail modal
   (`frontend/src/pages/marketplace.rs`) showing **all algorithm results**
   (backtest, WF per-segment, MC percentiles, deflated Sharpe, live PnL) +
   `[LIVE]` / `[VALIDATED]` badges. Strongest sales surface.
4. **Creator profile page** (new — none exists today): `/creator/:username`,
   reusing the marketplace card grid; published strategies + verified records +
   follower/earnings aggregates.

After Phase 2: shippable, revenue-generating, low-liability product on its own
(≈ Cryptohopper's verified-strategy marketplace).

---

## Phase 3 — Live copy from user leaders · ~3–5 wks · HIGH value, HIGH liability

1. **Promote a running bot to a "user leader"** — extend `copy_subscription`
   (`src/models/copy_subscription.rs`) so a follower can reference an internal
   creator strategy instead of only an exchange `leader_uid`.
2. **Mirror engine** — when the creator's bot fills (non-failed), fan out scaled
   orders to followers via the existing `src/copytrade/` infra, honoring each
   follower's allocation / leverage cap / symbol filters.
3. **⚠ Multi-instance safety** — copy workers are flagged **not yet
   execution-leased** (`COMMERCIAL_READINESS.md:55`). The fan-out **must** call
   `acquire_execution_lease` before placing follower orders, or scaling replicas
   double-trades.
4. **Performance fee to creator** — reuse the HWM machinery
   (`src/api/trading.rs` `calculate_performance_fee_state:1133` + on-chain
   `trading_bot_smart_contract/src/SwapPerformance.sol`), settling the cut to the
   **creator** with a **per-follower high-water mark**, feeding the same
   `creator_earnings` ledger from Phase 1.
5. **Non-custodial stays intact** — followers trade their own keys/bots; the
   leader can't withdraw; `risk_disclosure.rs` modal covers consent.

---

## Gates that are not engineering

- **Legal (blocking Phase 3).** Live user-leader copy-for-a-fee + verified-
  performance marketing is the scenario in `COMMERCIAL_READINESS.md §4`. Routing
  one user's trades to others for a performance fee likely changes the regulatory
  analysis vs. self-directed bots. Confirm with counsel before Phase 3 ships.
- **Verification must be real.** Rolling multi-fold WF only — a single split
  re-introduces the dishonesty the brand is built on removing.

---

## Sequencing

```
Phase 0 ─► Phase 1 ─► Phase 2     = shippable paid verified marketplace (Cryptohopper-like)
                          │
                          └─► Phase 3 (after counsel) = live user-leader copy (3Commas-like)
```

Phases 0–2 stand alone and earn revenue. Phase 3 reuses every table built in
0–2. Do not start Phase 3 until counsel clears it.

## New schema introduced

| Table | Owner service | Purpose |
|---|---|---|
| `strategy_verification` | Bot (read by Frontend) | engine-computed validation battery + live track record; trust anchor |
| `creator_earnings` | Frontend backend | per-creator credit ledger (snapshot sales + Phase-3 perf fees) |
| _(extend)_ `copy_subscription` | Bot | add internal-creator-strategy reference for Phase 3 |
| _(extend)_ `payouts` PrincipalType | Frontend backend | add `Creator` |
