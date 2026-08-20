# EpochalQuant — Upsell & Monetization Map

_Drafted 2026-07-17. Grounded in actual code gates (EpochalQuant_Bot / _Frontend / _Arbitrage), not aspiration._

## TL;DR

The product already has **five monetization axes wired into the code**. Three are live, two are
built-but-disabled, and one key entitlement is missing. The biggest near-term revenue is not new
features — it's **turning on dormant rails** and deciding strategy:

1. **Credit-wallet top-up is disabled** — the metered-compute business exists in schema but users can't buy credits.
2. **Performance fees are disabled** (`PERFORMANCE_FEES_ENABLED=false`) — a full tier-decreasing fee ladder is coded and dark.
3. **"Live execution" has no per-user entitlement** — it's only a global operator kill-switch, so the highest-intent upsell moment (paper→live) can't be sold today.

---

## The three-axis model

Most SaaS conflates these into one tier ladder at signup, when purchase intent is lowest. This
product's value narrative — **Idea → Paper → Live → Scale** — naturally spreads intent across the
funnel. Sell each axis at the moment it's needed, not all at signup.

| Axis | Billing shape | What it meters | Funnel moment |
|---|---|---|---|
| **Tier** | Recurring, feature-based | Which capabilities unlock | Signup / activation |
| **Capacity** | Recurring + one-time packs | How *much* you can run (bots, pairs, exchanges, volume) | "Scale my winner" |
| **Compute** | Consumable credits | Research runs (backtest / MC / WF / GPU) | "Prove the edge" |
| **Live-unlock** | Entitlement | Permission to trade real capital | Paper→Live (highest intent) |
| **Performance fee** | % of profit | Success-based; decreases with tier | Ongoing, aligns incentives |

---

## Current state — what's actually gated (from code)

### Tiers (`auth.rs:28-64`)
Free(0) · Basic(1) · Pro(2) · Advanced(3) · VIP(4) · Fund(5) · Enterprise(6).

Prices (`home.rs:558-684`): $0 / $14.70 / $34.70 / $69.70 / $99.70 / $169.70 / custom.

### Axis 1 — Tier (feature gates), LIVE
| Feature | Requires |
|---|---|
| Funds / Fund Manager | Fund+ |
| Orgs | Fund+ |
| White-label branding | Enterprise (org) |
| SAML SSO, audit export, dedicated infra | Enterprise |
| ML bots / train / predict | VIP+ |
| Priority research-compute lane | Fund+ |
| Higher-tier execution path | Advanced+ |

### Axis 2 — Capacity (numeric limits `auth.rs:274-467`), LIVE
Free→Ent across the ladder:
- Active bots: 3 / 6 / 15 / 40 / 75 / ∞ / ∞
- Max exchanges: 1 / 2 / 3 / 5 / 8 / 15 / ∞
- Copy-trading wallets: 0 / 1 / 4 / 8 / 20 / 100 / ∞
- Websocket conns: 1 / 3 / 15 / 40 / 75 / 100 / ∞
- **Monthly trade-volume cap (USD)**: $10k / $25k / $100k / $250k / $750k / $1M / uncapped
  - Has **one-time add-on packs (LIVE)**: `volume_10k`=$19, `volume_50k`=$69, `volume_250k`=$249 (`database/mod.rs:583`)

### Axis 3 — Compute (research metering), LIVE-but-under-monetized
- Backtests/yr: 10→5000 by tier; **walk-forward allowed on every tier** (deliberate honesty choice)
- Monte Carlo iters: 500→2M by tier
- Research datasets: 1/50k-rows → unlimited
- **Credit wallet (`user_api_credit_wallet`) exists**, $0.05/credit, 1 credit/call — **but top-up is DISABLED** (`product_api.rs:114`); credits only arrive via billing webhook.

### Axis 4 — Live-unlock, GAP (global flag only)
All `*_LIVE_ENABLED` env flags default OFF and are **operator-global**, not per-user:
`FUNDING_FADE_LIVE_ENABLED`, `DONCHIAN_LIVE_ENABLED`, `STOP_LOSS_LIVE_ENABLED`,
`POLYMARKET_LIVE_ENABLED`, plus workers. There is **no per-user / per-tier live entitlement** — so
"unlock live trading" cannot be sold as an upgrade today. This is the single biggest missing rail.

### Axis 5 — Performance fees, BUILT-but-DISABLED
`PERFORMANCE_FEES_ENABLED=false` (`billing_tiers.rs:19`). Coded ladder (bps of profit), decreasing
with tier: Starter 19.9% / Basic 16.9% / Pro 13.9% / Advanced 9.9% / VIP 5.9% / Fund 2.9% / Ent 0%.
A dark but powerful upgrade incentive: **higher tier = keep more of your winnings.**

---

## Recommended sequencing (revenue per unit of effort)

### Now (wire dormant rails)
1. **Enable credit-wallet top-up.** The metered-compute business is 90% built; flip `product_api.rs`
   top-up on and add a buy-credits surface. Sell against GPU backtests / deep WF / MC sweeps — the
   most defensible add-on and the one that fits the "research platform, not a bot" positioning.
2. **Add a per-user Live-execution entitlement.** Introduce a tier/flag that gates live trading per
   account (keep the global kill-switch as a safety layer above it). This unlocks the paper→live
   upsell — surface it *at the moment a paper bot proves out*, not at signup.

### Next (decide strategy, then flip)
3. **Performance-fee decision.** The ladder is built. Turning it on is a positioning call, not an
   engineering one: a decreasing-with-tier fee is a strong upgrade motor and aligns with the fund
   narrative, but it changes the pricing story from pure-SaaS to hybrid. Decide deliberately.
4. **Volume add-on packs — surface them.** They exist and work but aren't advertised. Show the pack
   offer at the moment a user hits their monthly cap (`trading.rs:1049`).

### Later (capacity expansion)
5. **Arbitrage tier axis.** `arbitrage_strategies` limits are coded (0/0/2/5/15/50/∞) but the module
   is locked (`ARBITRAGE_MODULE_LOCKED=true`). A whole capacity axis unlocks when arbitrage ships.

---

## Guardrails (don't break the moat)

- **Never paywall unratified alpha.** Repeated internal audits conclude most strategies aren't ratified
  edges. Gate *capacity and compute*, not *unproven strategies* — the honesty positioning is the moat.
- **Walk-forward stays on every tier.** Already a deliberate choice; keep it. Rigor is the product.
- **Keep paper trading generous.** Paper is the top of the upsell funnel; throttling it starves Live.

## Bugs found while mapping (fix before pricing changes)
- ~~**Tier enum mismatch:** `auth.rs:41` maps Fund=5/Enterprise=6, but `users.rs:613` maps
  Enterprise=5/Fund=6.~~ **FIXED 2026-08-18.** The `users.rs` half of this was already corrected;
  the live offender turned out to be a *different* file — the frontend backend's own private
  `UserTier` enum (`EpochalQuant_Frontend/backend/src/auth.rs`), which had **no `Fund` variant at
  all**: it mapped 5→Enterprise and let 6 fall through to Free. Since that enum is serialized into
  the `tier` JWT claim the bot backend gates on, every Fund subscriber (tier 5) was silently granted
  **Enterprise** entitlements, and every Enterprise customer (tier 6) was downgraded to **Free** and
  locked out. Fund MRR also reported as $0 via `tier_key_from_number(5) => "enterprise"`, whose price
  is 0 (custom). Canonical scheme is Fund=5 / Enterprise=6, matching what the Stripe and crypto
  writers persist; the frontend was moved to match the DB (never the reverse — renumbering would
  reinterpret existing rows). Locked in by `auth::tier_tests` round-trip tests.
- **Monte Carlo policy inversion:** Enterprise 1M iters < Fund 2M (`monte_carlo.rs:238`) — Fund
  out-ranks Enterprise on this one axis. Confirm intended.
