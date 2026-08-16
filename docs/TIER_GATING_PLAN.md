# Tier Gating & Packaging Plan

Status: **proposal, nothing implemented**
Date: 2026-07-23
Driver: competitor packaging review (Cryptohopper, 3Commas) — see §0.

---

## 0. Why

We are heavily **metered** and barely **gated**. `TierLimits::for_tier`
(`EpochalQuant_Bot/src/security/auth.rs:276`) carries 20+ countable axes, but a
grep of every `UserTier::` comparison outside the tier tables themselves finds
only four real feature gates in the whole backend:

| Gate | Location |
|---|---|
| ML indicator → VIP+ | `src/api/trading_bots.rs:342` |
| Org creation → Fund/Enterprise | `src/api/orgs.rs:65` |
| "Higher-tier execution" → Advanced+ | `src/api/trading.rs:304` |
| Volume-cap exemption → tier ≥ 6 | `src/api/trading.rs:1041` |

Consequence: a **free Starter account today gets live money execution**, plus
funding-fade (our only ratified edge), grid, market-making, donchian,
options/VRP, the risk-management layer, the protective-exit engine, the decision
journal, performance analytics, multi-pair + risk distributor, walk-forward,
Monte Carlo and the research report. Throttled only by counts.

Cryptohopper charges $107.50/mo for "market making and arbitrage". 3Commas
charges $50/mo just to touch futures. Neither has *any* free live trading.

### Positioning constraint (hard)

The north star is a **quant research platform**, not a bot farm
(`feedback_product_vision_research_platform`). That dictates the split:

> **Free = unlimited research + unlimited paper + the full honest validation stack.**
> **Paid = permission to deploy real capital, and how much / how fast / with what rails.**

This is *more* generous than Cryptohopper's free tier on the axis we're best at,
and it makes the first paid dollar a real event rather than a quota bump.

### Non-goals

- **Walk-forward validation stays free on every tier.** The comment at
  `src/api/backtest.rs:318-323` already argues this and it is correct. Paid tiers
  buy *capacity* (runs, sweep depth, segments), never access to the honest test.
  Same for the REJECTED verdict in the research report. Gating this destroys the
  only differentiator neither competitor has.
- No price changes in this plan. Ladder stays Starter free / Basic $14.70 /
  Pro $34.70 / Advanced $69.70 / VIP $99.70 / Fund $169.70 / Enterprise.
- No repackaging of Enterprise (already negotiated per contract).

---

## 1. Architecture: one entitlement registry

**Problem to avoid:** scattering `matches!(tier, UserTier::Pro | ...)` across 40
call sites. We already have a documented drift hazard — `auth.rs:278-281` warns
that bot/backtest/MC limits must be hand-synced across `auth.rs`,
`free_tier.rs` and the frontend `home.rs`. Adding 20 ad-hoc gates makes that
worse.

**Solution:** a single new module, `EpochalQuant_Bot/src/security/entitlements.rs`,
that is the *only* place a feature→tier mapping is written.

```rust
// src/security/entitlements.rs  (new)

/// Every gateable capability in the product. Adding a variant forces you to
/// give it a tier in `min_tier` (non-exhaustive match = compile error).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Feature {
    // execution
    LiveTrading,
    BotTypeFundingFade,
    BotTypeGrid,
    BotTypeMarketMaking,
    BotTypeDonchian,
    BotTypeCashCarry,
    BotTypeOptions,
    OnChainExecution,
    // risk
    ProtectiveExitAdvanced,   // trailing / ladder / partial / break-even / time
    RiskLayerPortfolioCaps,
    RiskLayerBreakers,
    // portfolio
    MultiPairWatchlist,
    RiskDistributor,
    // analytics & research
    AccountWideAnalytics,
    ScheduledReports,
    ReportExport,
    // integrations
    InboundWebhooks,          // TradingView (see §6)
    DeveloperApiRead,
    DeveloperApiWrite,
}

pub fn min_tier(f: Feature) -> UserTier { /* the ONLY mapping table */ }

/// Numeric rank, reusing the canonical scheme in `api/users.rs:613-619`.
pub fn rank(t: &UserTier) -> u8 { .. }

pub fn allows(tier: &UserTier, f: Feature) -> bool {
    rank(tier) >= rank(&min_tier(f))
}

/// Standard 402-shaped refusal so every gate produces an identical,
/// frontend-parseable upgrade prompt.
pub fn require(tier: &UserTier, f: Feature) -> Result<(), UpgradeRequired> { .. }
```

Refusal payload (uniform across all gates — the frontend renders one component):

```json
{
  "success": false,
  "error": "upgrade_required",
  "feature": "bot_type_market_making",
  "current_tier": "basic",
  "required_tier": "advanced",
  "message": "Market-making bots are available on Advanced and above."
}
```

Status code: **402 Payment Required** (distinct from 403 = risk-ack /
org-policy, which already uses 403 at `trading_bots.rs:2549`). Keeping the codes
distinct matters — the frontend must show "upgrade" vs "acknowledge risk" vs
"blocked by your org", and today those would be indistinguishable.

### Kill switches + grandfathering (mandatory, ships with Phase 0)

Every gate is inert until switched on, matching the repo's existing convention
(`VOLUME_FEES_ENABLED`, `FUNDING_FADE_LIVE_ENABLED`, `STOP_LOSS_LIVE_ENABLED`,
`ARBITRAGE_MODULE_LOCKED`):

- `ENTITLEMENTS_ENFORCED` — master switch, **default `false`**. When false,
  `require()` logs the would-be refusal and returns `Ok`. This gives us a
  **shadow mode**: run it in prod for 2 weeks and read the telemetry to see
  exactly how many real users each gate would have broken *before* enforcing.
- `ENTITLEMENTS_GRANDFATHER_BEFORE` — RFC3339 timestamp. Users created before it
  are exempt from `LiveTrading` specifically.
- Per-user escape hatch: `users.entitlement_overrides JSONB` (new column,
  admin-settable from the Vault panel), so support can unblock an individual
  account without a deploy. Mirrors the existing `amount_tradeable` override
  pattern.

**Grandfathering is not optional for `LiveTrading`.** There are existing free
accounts running live bots. Breaking them without notice is both a support
disaster and, arguably, a bait-and-switch on advertised limits. Plan is: exempt
existing accounts permanently, gate new signups.

---

## 2. Phase 0 — registry + shadow mode (no behaviour change)

Ship the plumbing with zero user-visible effect.

1. New `src/security/entitlements.rs` per §1.
2. Migrate the four existing ad-hoc gates onto it (`ml_allowed_for_tier`,
   `is_higher_tier_execution_enabled`, org creation, volume-cap exemption) so
   there is exactly one mapping table from day one.
3. New endpoint `GET /api/tiers/entitlements` → the full feature×tier matrix,
   serialised straight from `min_tier`. **The frontend and pricing page read
   this instead of hardcoding.** This is what kills the drift hazard the
   `auth.rs` comments warn about.
4. Telemetry: every `require()` call emits a `lead_scoring` event
   (`entitlement_blocked`, with `feature` + `tier`) via the existing
   `track_user_event_best_effort` helper. In shadow mode this is the entire
   point — it tells us the revenue and the breakage of each gate before we
   commit.
5. `ENTITLEMENTS_ENFORCED=false` everywhere.

**Exit criterion:** two weeks of shadow telemetry in prod.

Effort: ~1 day. Risk: none.

---

## 3. Phase 1 — the live-execution gate (the big lever)

Single highest-impact change. Starter becomes **paper + research only**; live
execution starts at Basic ($14.70).

### Backend

Two insertion points, both already have a gate-shaped hole right where we need it:

- `src/api/trading_bots.rs:2545-2559` — `create_bot`, immediately after the
  existing risk-acknowledgement check and before the org-governance check.
- `src/api/trading_bots.rs:3102-3106` — `update_bot`, the sim→live transition.

Order matters: **entitlement → risk-ack → org policy.** Cheapest and most
deterministic check first, and it means a Starter user never sees a risk
disclosure for something they can't do anyway.

Also needs covering (otherwise the gate leaks):
- `src/api/trading.rs` manual buy/sell endpoints — a Starter user must not be
  able to bypass bots and trade manually against real funds.
- `src/api/limit_orders.rs`, `src/api/dca.rs`, `src/api/sniper.rs` — same.
- `src/api/copytrade_live.rs` — live mirroring is live money.
- The bot runner/worker path: a bot that was live *before* a downgrade must be
  forced back to `simulation_mode = true`, not silently keep trading. Downgrade
  handling is the easy thing to forget here.

### Starter's consolation prize (do this in the same PR)

Gating live for free users without giving anything back is a straight
downgrade. Compensate on the research axis, which costs us little and is
on-brand:

- Raise Starter `backtests` 10 → 25/day and `monte_carlo_simulations` 10 → 25/day
  (`auth.rs:293-294`).
- Raise Starter `active_bots` 3 → 10 **for paper bots only** (needs
  `active_bots` to split into `active_paper_bots` / `active_live_bots` in
  `TierLimits` — a genuinely better model regardless, since paper bots cost us
  compute but carry no execution risk).
- Keep the full 5-segment walk-forward and the research report verdict.
- Marketing line: *"Unlimited honest validation, free forever. Pay when you go
  live."*

### Downstream sync (three files, per the `auth.rs:278-281` warning)

- `src/api/free_tier.rs:61-91` and `:93-280` — `/api/tiers` payload.
- `pricing_data.rs` + i18n bullet keys — Starter bullets must say "paper
  trading" not "manual trading".
- The tier capability matrix `free_tier.rs:286-442` — currently claims Starter
  gets "Standard execution lane"; must change.

### Frontend

- Bot form (`bot_form.rs`, now the 4-step wizard): the Live/Paper selector
  disables Live with an inline upgrade prompt for tier 0.
- `provision_starter_bot` (`free_tier.rs:698`) already creates the starter bot
  with `simulation_mode: true` — no change needed, which is a good sign the
  paper-first default was already the intent.
- New shared `<UpgradeRequired>` component keyed on the 402 payload from §1.

Effort: ~3 days backend + ~1 day frontend. Risk: **high** (revenue-affecting,
touches the live-money path). Ship behind `ENTITLEMENTS_ENFORCED` with
grandfathering, enable for new signups only, watch churn for 2 weeks.

---

## 4. Phase 2 — bot-type gates

Direct mirror of Cryptohopper putting "market making and arbitrage" at Hero
($107.50) only.

| Bot type | Min tier | Rationale |
|---|---|---|
| `signal` | Starter | the on-ramp |
| `grid` | Basic | commodity — 3Commas sells it at $20 |
| `donchian` | Basic | published, classic |
| `funding_fade` | **Pro** | our only ratified return edge; currently free |
| `market_making` | **Advanced** | Cryptohopper: top tier |
| `cash_carry` | Advanced | basis trade, needs futures |
| options / VRP | **VIP** | unratified (15 trades), high-touch |
| arbitrage | VIP/Fund | still globally off via `ARBITRAGE_MODULE_LOCKED` |

### Implementation

Single insertion point: `validate_grid_bot_config` at
`src/api/trading_bots.rs:1334` already dispatches on `bot_type` and returns
`Option<String>` for rejection. Rename it (it's misnamed — it validates all bot
types) to `validate_bot_config`, thread `&UserTier` through, and add the
entitlement check per branch.

Caveat: it currently returns a plain `String` reason rendered as a 400. Needs
widening to a small enum so an entitlement failure produces the 402 shape rather
than being mistaken for a malformed config.

Also: the strategy library / preset catalog must show locked bot types with a
tier badge rather than hiding them — locked-but-visible converts, hidden
doesn't. This fits the existing preset card design
(`project_strategy_presets_situational` already leads each card with an
✅ON/⛔OFF state; a 🔒Pro badge is the same visual language).

Effort: ~1.5 days. Risk: low.

---

## 5. Phase 3 — capability gates

All already-built features. Each is a check at one or two call sites.

| Capability | Min tier | Where |
|---|---|---|
| Protective exit: single stop + single TP | Starter | `trading/protective_exit.rs` |
| Protective exit: trailing, TP ladder, partials, break-even, time-stop | **Basic** | validate `ProtectiveExitConfig` (`protective_exit.rs:45`) at bot create/update |
| Risk layer: portfolio %-caps | **Pro** | `src/api/risk.rs` |
| Risk layer: DD breakers + auto-liquidate | **Pro** | `src/api/risk.rs` |
| Multi-pair watchlist | **Pro** | `watchlist` field, `trading_bots.rs` |
| Risk distributor (auto allocation) | **Pro** | `trading/risk_distributor.rs` |
| Account-wide analytics + Sharpe/Sortino/DD | **Basic** (per-bot free) | `src/api/performance.rs` |
| Scheduled reports | **Pro** | notifications module |
| Report export / PDF | **Pro** | `src/api/report_export.rs` (branding already Enterprise) |
| Developer API read-only | **Pro** | `src/api/product_api.rs:350` `permission_allows` |
| Developer API read/write | **Advanced** | same — copies 3Commas exactly |
| On-chain / DEX / Solana swaps | **Advanced** | `is_higher_tier_execution_enabled` already at `trading.rs:304`; just re-express it as `Feature::OnChainExecution` |
| Custom CSV datasets | already tiered | `research_data.rs:45` — leave alone |

### Decision-journal retention (cheapest gate in SaaS)

`trading/decision_log.rs` currently writes `bot_decision_log` with a **fixed
90-day TTL**. Make the TTL tier-dependent at write time: 7d Starter / 30d Basic /
90d Pro / 365d Advanced+ / unlimited Fund.

Note the wrinkle: Cassandra TTL is set per-write, so a tier upgrade does **not**
retroactively extend already-written rows. Either accept that (document it: "new
decisions retained longer") or write at the max TTL and filter on read by tier.
Recommend **filter-on-read** — it makes upgrades feel instantly valuable, which
is the whole point of a retention gate.

Effort: ~3 days total. Risk: low-medium (the risk-layer gates touch live safety
code — a gate must never *disable* a stop-loss a user already configured; on
downgrade, existing protective config keeps running, only *editing* is blocked).

**This is a hard rule for every safety feature: gates block creation, never
enforcement.** A user who downgrades must not silently lose their stop-loss.

---

## 6. Phase 4 — new metering axes

Two axes the competitors sell that we don't, both cheap for us because the data
and the machinery already exist.

### 6.1 Backtest history depth (3Commas sells exactly this: 1yr / 2yr / unlimited)

Add `max_history_days: Option<u32>` to `BacktestResearchPolicy`
(`src/api/backtest.rs:324`) and to the Monte Carlo policy
(`monte_carlo.rs:240`):

| Tier | History |
|---|---|
| Starter | 1 year |
| Basic | 2 years |
| Pro | 5 years |
| Advanced | full |
| VIP+ | full + L2/tick features |

One field, one clamp on the data-service query. We already hold years of bars
(`past_data`, 2.2GB local — see `project_saved_results_gitignored`), so this is
pure packaging with no new cost.

### 6.2 Bot timeframe floor (Cryptohopper's check-interval lever, 10/5/2 min)

Unlike most gates in this document, this one maps to **genuine marginal compute
cost** — a 1m bot is 60× the tick load of a 1h bot.

| Tier | Minimum timeframe |
|---|---|
| Starter | 1h |
| Basic | 15m |
| Pro | 5m |
| Advanced+ | 1m |

⚠️ Blocker: `provision_starter_bot` hardcodes `timeframe: "1m"`
(`free_tier.rs:777`). Must change to `"1h"` in the same PR, and existing
starter bots need a migration or a grandfather exemption.

Effort: ~2 days. Risk: medium (timeframe floor changes behaviour of existing
bots — grandfather, don't retro-apply).

---

## 7. Phase 5 — close the competitive gaps

Ranked by how often each is the actual buying reason. These are **new features**,
not gates, and each deserves its own scoping doc; listed here so packaging and
roadmap stay in one place.

### 7.1 Inbound TradingView webhooks — **largest single gap**

3Commas ships this on *every* plan; it is table stakes in this category. We have
only **outbound** org event webhooks (`src/api/webhooks.rs` — org-scoped, RBAC'd,
HMAC-signed dispatch). There is no `POST /webhook/{token}` → open/close position
path anywhere.

Sketch:
- New `bot_webhook_tokens` table: per-bot opaque token, HMAC secret, revocable.
- `POST /api/webhook/{token}` — unauthenticated by JWT, authenticated by the
  token + optional HMAC of the body. Must be **aggressively rate-limited** and
  **replay-protected** (nonce or timestamp window), because a leaked token is a
  live-money trigger.
- Payload → an `Action { side, size, reduce_only }` applied through the
  *existing* execution path, so every risk rail, protective exit and org policy
  still applies. **No bypass lane.**
- Gate at **Pro+**. 3Commas gives it away; we charge, but we pair it with the
  risk layer and validation stack they don't have.

Effort: ~1 week. This is the one item where we're straightforwardly behind.

### 7.2 Self-serve trial

`tier_expires_at` machinery already exists (`api/users.rs:1463`) and the BloFin
promo drives it. Missing: a "start 14-day Pro trial" button + one-per-account
dedupe + expiry→downgrade worker (the crypto-billing expiry worker is a template).
Both competitors have a trial; we have none. Effort: ~2 days.

### 7.3 Fund tier is invisible

`pricing_data.rs:25` renders free/basic/pro/advanced/vip/enterprise. **Fund
($169.70, unlimited bots) is not on the public pricing page** — we built a tier
buyers cannot find. Effort: ~1 hour. Do this first, it's free money.

### 7.4 Volume overage instead of a wall

We hard-block at the monthly volume cap. `volume_addon_catalog` packs exist
(`api/users.rs:396`) but are opt-in. Auto-overage (bill the next pack, warn at
80%) converts far better than a hard stop and is strictly better for the user
than having their bots halt mid-position. Effort: ~2 days.

### 7.5 Deferred (own docs, not this plan)

Market scanner/screener · event-based triggers · mobile app · visual strategy
designer · marketplace monetization (`docs/MARKETPLACE_CREATOR_PLAN.md`) · free
copy-bots as an acquisition funnel.

**AI assistant — deliberately deferred.** Both competitors ship one, but an "AI
strategy generator" that emits unvalidated strategies is precisely what our
positioning says we are not. The defensible version is *"AI explains your
walk-forward report and tells you why it was rejected"* — a research-comprehension
aid, not an alpha oracle. Worth building; wrong to copy.

---

## 8. Cross-cutting work

- **Frontend upgrade prompts.** One `<UpgradeRequired>` component driven by the
  402 payload. Every gate is then consistent for free. Locked features render
  visible-with-a-🔒-badge, never hidden.
- **`/api/tiers/entitlements` as the single source of truth.** Pricing page,
  register flow and in-app gates all read it. Delete hardcoded feature bullets.
- **i18n.** Every new gate message needs pt-BR (both competitor pages reviewed
  were the Brazilian ones — that's the market signal).
- **Tests.** For each `Feature`: one test that the min tier passes and
  min-tier-minus-one gets a 402. Plus a downgrade test per safety feature
  asserting **existing protective config keeps enforcing**.
- **Admin.** Vault panel needs an `entitlement_overrides` editor.
- **Docs.** Update `docs/POSITIONING.md` and `docs/COMMERCIAL_READINESS.md`.
- **wasm check** (per `reference_frontend_wasm_check`):
  `cargo check -p epochalquant_frontend --target wasm32-unknown-unknown --no-default-features --features web`

---

## 9. Sequencing

| # | Phase | Effort | Risk | Revenue |
|---|---|---|---|---|
| 1 | §7.3 Fund on pricing page | 1h | none | immediate |
| 2 | §2 Phase 0 registry + shadow mode | 1d | none | — (de-risks all below) |
| 3 | §4 Phase 2 bot-type gates | 1.5d | low | high |
| 4 | §5 Phase 3 capability gates | 3d | low-med | medium |
| 5 | §6 Phase 4 new meters | 2d | med | medium |
| 6 | §3 Phase 1 live-execution gate | 4d | **high** | **highest** |
| 7 | §7.2 trial + §7.4 overage | 4d | low | high |
| 8 | §7.1 inbound webhooks | 1w | med | competitive parity |

Deliberately **not** in ladder order. Phase 0 first because shadow telemetry
tells us what Phase 1 will actually cost before we commit to it. The
live-execution gate lands *after* the cheap gates, so by the time Starter loses
live trading, Basic already has a visibly fatter feature list to upgrade into —
otherwise the first month is pure churn with nothing to convert to.

Total: ~4 weeks of focused work, of which ~1 week is the gating itself and the
rest is closing gaps.

---

## 10. Open decisions

1. **Does Starter lose live trading?** (§3) Everything hinges on it. Highest
   conviction, highest churn risk. Shadow mode in Phase 0 answers the "how many
   users" half empirically — but the strategic half is a judgment call.
2. **Grandfather permanently, or with a sunset?** Recommend permanently for
   `LiveTrading` — the cohort is small and finite, and a sunset converts a
   goodwill story into a betrayal story.
3. **Timeframe floor at all?** (§6.2) The only gate here that degrades an
   existing user's strategy rather than blocking a new one. It's also the only
   one with a real cost justification. Could ship for new bots only.
4. **funding_fade at Pro or Advanced?** It is our only ratified edge — arguably
   the single best reason to pay us. Pro ($34.70) maximises adoption and word of
   mouth; Advanced ($69.70) maximises ARPU. Recommend **Pro**: the edge is
   public research, its value compounds with the risk rails sold above it, and
   under-pricing our one proven thing buys credibility we currently need more
   than margin.
