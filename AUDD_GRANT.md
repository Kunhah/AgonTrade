# EpochalQuant — AUDD Grant Proposal

This is the application narrative for the SOLAUDD (via Superteam) and
AUDDapt (via AUDC) grant programs. The technical reference for the
Solana implementation lives in [SOLANA.md](SOLANA.md) — every claim
below links back to a file you can audit.

---

## Thesis

> Australian users today have to convert AUD → USDC → trade → USDC →
> AUD. Each hop is a fee, a tax event, a slippage point, and a
> regulatory question. EpochalQuant lets them stay in AUDD end-to-end:
> deposit AUDD, trade across the Solana ecosystem, settle profit (and
> pay performance fees) back in AUDD, withdraw AUDD. The on-chain
> high-water-mark and performance fee are denominated in AUDD; Pyth
> `FX.AUD/USD` provides the AUD↔USD context needed for tax reporting.

This makes AUDD load-bearing in three layers:

1. **Settlement asset** — every position closes into AUDD before the
   user can withdraw, so AUDD is the canonical post-trade balance.
2. **Accounting unit** — the on-chain `UserVault.high_water_mark` and
   the performance-fee skim are denominated in AUDD's raw mint units
   (1e6). Pyth `FX.AUD/USD` is read on every settle for tax-reporting
   metadata in events.
3. **Fee unit** — the protocol fee receiver collects fees in AUDD.
   AUDC (or any treasury we negotiate with) ends up holding a
   continuous AUDD inflow proportional to platform trading volume.

---

## Why we're credible builders, not idea-stage

The Anchor program exists, integrates Jupiter v6, has been refactored
to support arbitrary settlement assets (with AUDD as the first
production target), and is symmetric with our seven-chain EVM stack:

- **Anchor program** — vault PDAs, deposit / withdraw, two trading
  instructions (no-fee `swap_via_jupiter`, HWM-based-fee `settle`),
  admin instructions, on-chain risk config, Anchor events for
  transparency. See
  [solana_program/programs/epochal_swap/](EpochalQuant_Frontend/solana_program/programs/epochal_swap/).
- **Bot integration** — Jupiter `/quote` + `/swap-instructions`, Borsh
  encoding, dispatch on settlement mint, Jito bundle support. See
  [solana.rs](EpochalQuant_Bot/src/web3/chains/solana.rs).
- **Symmetric EVM stack** across seven chains including **Base, where
  AUDD is also deployed** (`0x449B3317…AAe65`). One execution layer
  speaks AUDD on two networks.
- **Performance-fee tier ladder** (Starter 19.9% → Fund 2.9%) defined
  in [billing_tiers.rs](EpochalQuant_Bot/src/api/billing_tiers.rs).
- **Treasury indexer** with public endpoint
  [`GET /api/v1/solana/treasury`](EpochalQuant_Bot/src/api/solana_treasury.rs).
- **Agent tool surface** — JSON-schema tool descriptors so an LLM
  agent can read treasury stats and trade in AUDD on the user's
  behalf. See
  [solana_tools.rs](EpochalQuant_Agent/src/solana_tools.rs).

The Solana program is **deliberately asset-agnostic**: AUDD is one
preset constant. This is a feature for the grant — the framework is
production-grade infrastructure that any AUD stablecoin (or, in the
future, any other regulated stablecoin) can be deployed on. AUDD is
the first deployment we're standing up.

---

## How the AUDD-specific deployment is configured

A fresh deployment registers AUDD as the settlement asset by calling
`initialize_protocol` with:

| Argument | AUDD value |
|---|---|
| `settlement_mint` | `AUDDttiEpCydTm7joUMbYddm72jAWXZnCpPZtDoxqBSw` |
| `settlement_decimals` | `6` |
| `settlement_pyth_feed_id` | `0x67a6f93030420c1c…2854a80` (Pyth `FX.AUD/USD`) |
| `settlement_pyth_max_staleness_secs` | `60` |

After this, every `settle` instruction:

1. Routes the user's position into AUDD via Jupiter v6
2. Reads Pyth `FX.AUD/USD` and embeds the realised price in the event
3. Computes profit-above-HWM in raw AUDD units
4. Skims `fee_bps × profit / 10_000` to the fee receiver's AUDD ATA
5. Advances the user's HWM, post-fee

This satisfies the AUDDapt criteria:

- **Depth of AUDD integration** — settlement asset, accounting unit,
  fee unit
- **Use case quality and clarity** — Australian-fiat trading
  infrastructure
- **Execution capability** — real, tested Anchor + Rust code; 14
  passing unit tests
- **Regulatory awareness** — AUD-denominated PnL, AUD/USD price
  embedded in events for tax reporting, on-chain risk policies
- **Production-focused** — Jito bundle submission, atomic tip-in-tx,
  HWM-based fees that don't penalise multi-hop strategies

---

## Compliance with the AUDD exclusivity clause

> *"Must integrate AUDD exclusively for AUD stablecoin purposes for six
> months post-grant."*

Our AUDD-settled deployment treats AUDD as the sole AUD-denominated
unit. The framework is asset-agnostic, but the *AUD deployment* is
AUDD-only — there's no UI affordance to pick another AUD stablecoin.
On the EVM side, the same holds: when we offer an AUD-denominated UX,
it's AUDD on Base (`0x449B3317…AAe65`), exclusively.

Compliance is the default by construction.

---

## Why the cross-chain story is an advantage, not a distraction

AUDC has deployed AUDD on eight networks. We support two of them
(Solana + Base) with one execution layer — the same `Chain` trait, the
same fee ladder, the same HWM accounting model. A grant reviewer can
read this as: **EpochalQuant is the canonical place for AUDD trading
infrastructure**, not "an EVM bot bolted on to Solana."

The grant submission leads with Solana. Base is a footnote showing
breadth of competence.

---

## Funding ask

**Target tier: AUDDapt $50,000 AUD ("near-production with meaningful
transaction activity")** + SOLAUDD up-to-10k AUDD as a stacked Solana-
ecosystem grant.

If $50k is out of reach until we have measurable activity, the next
target is **$25,000 AUD ("MVP/pilot products with defined user
adoption")** which is achievable today after a devnet deploy + one
end-to-end demo transaction.

Use of funds:

- **Anchor program audit** (Otter/OtterSec or Neodyme equivalent) —
  the gating factor for any user actually depositing AUDD
- **Jito bundle infrastructure** and a private RPC contract
- **Devnet → mainnet operational runway** (RPC, monitoring, Pyth pulls)
- **Six months of treasury reporting maintenance**

---

## Application checklist

Before submitting:

- [ ] Replace the placeholder program id in
      [lib.rs](EpochalQuant_Frontend/solana_program/programs/epochal_swap/src/lib.rs)
      with a real devnet deployment
- [ ] Run `initialize_protocol` on devnet with the AUDD args above
- [ ] Stand up a Pyth receiver worker for `FX.AUD/USD`
- [ ] Produce one demo transaction on devnet showing AUDD deposit →
      swap → profit → fee → AUDD withdraw, with a non-zero
      `settlement_fee` in the `Settled` event. Capture the explorer
      URL and paste it into the application.
- [ ] Anchor program audit scoped (auditor name + budget agreed) even
      if not complete at submission
- [ ] `solana_treasury` endpoint live with a public health URL
- [ ] [SOLANA.md](SOLANA.md) referenced as the technical proposal
- [ ] [AUDD_GRANT.md](AUDD_GRANT.md) (this file) as the application
      narrative

---

## Linked grant pages

- [SOLAUDD via Superteam](https://superteam.fun/earn/grants/audd-grants) — 1k–10k AUDD per grant
- [AUDDapt program](https://www.audd.digital/auddapt-grant-program/) — $10k / $25k / **$50k** AUD tiers, $250k pool round 1
- [Superteam Brazil Grants](https://earn.superteam.fun/grants/solana-foundation-brazil-grants) — applicant is Brazil-based; potential stack
