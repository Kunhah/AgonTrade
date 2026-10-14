# Stellar Trading — Implementation Plan

Status: proposal (2026-09-28). Nothing here is built yet.

This plan adds Stellar as a trading chain alongside the seven EVM chains,
Solana ([SOLANA.md](SOLANA.md)) and the planned Starknet integration
([STARKNET_PLAN.md](STARKNET_PLAN.md)). It uses the same two-phase shape as
the Starknet plan, and where the two share work (the `build_wallet_calls` trait
method, the dashboard chain switcher) whichever ships second reuses it.

## 1. Summary

| Phase | What users get | New on-chain code | Rough size |
|-------|----------------|-------------------|------------|
| **1. Wallet swaps** | Quote and swap Stellar assets (XLM, USDC, EURC, AUDD, …) from the dashboard, signed in the user's own wallet, with trustline setup handled for them. Our volume fee is paid in the same transaction. | None | ~2–2.5 weeks |
| **2. Bot-managed vaults** | Parity with Solana's `epochal_swap`: deposit, bot trades under on-chain risk limits, fee at settle, settling into AUDD. | Soroban contract `epochal_vault` + audit | ~5–6 weeks + audit, **gated on Soroban liquidity** (see §6) |

Stellar fits the product's existing direction because it is AUDD's original
home. Novatti launched AUDD on Stellar in November 2022 and reports over $1B of
volume there, and the Solana program already settles into AUDD
([AUDD_GRANT.md](AUDD_GRANT.md)). Stellar's audience is stablecoin and FX
users more than DeFi traders, so the first version should present Stellar as
an **AUDD / USDC / EURC / XLM rail**, not a long-tail token market.

## 2. Background: how Stellar differs from what we already run

- **Two execution worlds.** *Classic* Stellar has a built-in order-book DEX
  (SDEX), classic AMM pools and path payments. *Soroban* is the smart-contract
  layer, where Soroswap, Aqua and Phoenix run. A route lives in one or the
  other, and the two build different transactions.
- **One-operation rule for Soroban.** A classic transaction can hold up to 100
  operations, executed atomically. A Soroban transaction holds **exactly one**
  `InvokeHostFunction` operation. So we can append a fee payment to a classic
  path payment, but not to a Soroban swap. This rule decides how the fee is
  taken (§3).
- **Trustlines.** An account must opt in to each issued asset (`ChangeTrust`)
  before it can hold it. Each trustline locks 0.5 XLM of base reserve, and an
  account needs at least 1 XLM to exist. A swap into an asset the user hasn't
  trusted fails, so the UI has to detect that and add the trustline first.
- **Assets have two identities.** A classic asset is `CODE:ISSUER` (e.g.
  `USDC:GA5Z…`); on Soroban the same asset is a Stellar Asset Contract (SAC)
  address `C…`. Soroswap quotes use contract addresses. Keep one table mapping
  each supported asset to its code, issuer, SAC address and decimals (7 for
  classic assets).
- **Keys and addresses.** Accounts are ed25519 keys shown as `G…` strkeys, the
  same curve as Solana but a different encoding. Transactions are XDR, signed
  over the network passphrase
  (`Public Global Stellar Network ; September 2015`).
- **Fees are tiny and flat** for classic (100 stroops = 0.00001 XLM per
  operation). Soroban adds a resource fee that comes from `simulateTransaction`.
  Gas cost is not a concern the way it is on EVM.
- **Horizon is winding down.** SDF says Horizon is nearing end-of-life: it
  still gets protocol-compatibility updates but no new features, and SDF's
  public instance keeps one year of history. Stellar RPC is the replacement,
  but **RPC has no path finding, no order-book or offers endpoints, and no
  direct trustline listing** (those come from ledger entries). The plan
  therefore avoids depending on Horizon wherever it can.

## 3. Liquidity source and fee collection

### Primary: Soroswap Aggregator API

Soroswap's aggregator quotes and routes across **SDEX, Soroswap, Aqua and
Phoenix** in one call and returns a ready-to-sign XDR. It is the closest
Stellar equivalent of Jupiter or AVNU, and it keeps Horizon path finding out of
our code.

- Base URL `https://api.soroswap.finance`; **requires a free API key**
  (`sk_…`), registered at `api.soroswap.finance/register`.
- Quote: `assetIn`, `assetOut` (contract addresses), `amount`,
  `tradeType: EXACT_IN`, `protocols: [sdex, soroswap, aqua, phoenix]`,
  `slippageBps`, `maxHops`, **`feeBps`**.
- Build: `quote`, `from`, `to`, **`referralId`** (fee recipient; required when
  the quote has `feeBps`) → `xdr`.
- Full reference: `https://api.soroswap.finance/docs`.

So our fee goes in as `feeBps = fee_bps` and `referralId =
STELLAR_FEE_ACCOUNT`, much like AVNU's integrator fee.

To confirm in the Phase 0 spike:
- Exact REST paths and the API-key header name. The SDK hides them, and the
  public docs page does not list them.
- **Where the fee is enforced for each route type.** For Soroban routes it
  should be inside the aggregator contract. For SDEX routes, Soroswap may
  return a classic path-payment XDR, and we need to see whether the fee is
  still included. If it is not, use the fallback below for those routes.
- Rate limits at our volume.
- Some integrators report the Phoenix adapter as unreliable. Start with
  `sdex, soroswap, aqua` and add Phoenix after testing.

### Fallback: classic path payment we build ourselves

When the aggregator is down, or when an SDEX route comes back without our fee:

1. Horizon `GET /paths/strict-send` for candidate paths. Use a
   self-hosted or third-party Horizon (QuickNode, Validation Cloud, etc.), since
   SDF's public instance is being wound down.
2. Build one **classic** transaction, atomic:
   `[ChangeTrust (if needed), PathPaymentStrictSend(dest = user, destMin), Payment(fee → STELLAR_FEE_ACCOUNT)]`.
   Take the fee in the **sell** asset (`fee_bps × amount_in`, and send
   `amount_in − fee` through the path), so it is exact and known before
   execution. The fee account must hold a trustline to every asset we charge
   in, so charge only in the Phase 1 asset list.

This fallback has no one-op limit, so it can also bundle the trustline and the
swap into one signature, which is a better UX than the aggregator path.

## 4. Phase 0 — spike (3 days)

Throwaway code in `EpochalQuant_Bot/examples/stellar_probe.rs`:

1. Get a Soroswap API key; quote XLM→USDC and USDC→AUDD with `feeBps=30`.
   Build, sign with a test key, submit via Stellar RPC `sendTransaction`. On
   stellar.expert, confirm the fee reached the referral account, **separately
   for a Soroban route and an SDEX route**.
2. Build and submit the fallback classic transaction (trustline + path payment
   + fee) for USDC→AUDD.
3. From a bare HTML page, sign both XDRs with Freighter, xBull and LOBSTR
   (WalletConnect) through Stellar Wallets Kit.
4. Measure AUDD depth: how much AUDD↔USDC can trade at ≤0.5% impact on SDEX
   versus on Soroban AMMs. This number decides Phase 2 (§6).

Exit criteria: the fee lands for both route types (or we know which routes
need the fallback), the three wallets sign, and the AUDD depth numbers are
recorded in this doc.

## 5. Phase 1 — wallet swaps (non-custodial, no contract)

### 5.1 Bot (`EpochalQuant_Bot`)

**Dependencies** (`Cargo.toml`): `stellar-xdr` (official XDR types, with
`curr` + base64 features) and `stellar-strkey` for address encoding. Talk to
Stellar RPC and the Soroswap API over the existing `reqwest`. Evaluate the
official `stellar-rpc-client` crate before hand-rolling JSON-RPC. There is no
server-side signing in Phase 1.

**Chain abstraction** — [web3/chains/mod.rs](../EpochalQuant_Bot/src/web3/chains/mod.rs):
- Add `ChainKind::Stellar`, `pub mod stellar;`, and a `"stellar"` arm in
  `ChainRegistry::build_chain`.
- Reuse `build_wallet_calls(&ExecuteRequest) -> Result<serde_json::Value>` from
  the Starknet plan, or add it here if Stellar ships first. For Stellar it
  returns `{ "xdr": "<base64>", "network_passphrase": "…", "route_kind": "soroban" | "classic" }`.

**New file** `src/web3/chains/stellar.rs` → `StellarChain`:

| Trait method | Implementation |
|--------------|----------------|
| `kind` / `name` | `ChainKind::Stellar` / `"stellar"` |
| `quote` | Soroswap quote with `feeBps = fee_bps`. `raw` holds the full Soroswap quote object plus `route_kind`. If the aggregator fails, fall back to Horizon strict-send and mark the quote `classic_fallback`. |
| `build_wallet_calls` | Soroban/aggregator: Soroswap build with `referralId = STELLAR_FEE_ACCOUNT`. Classic fallback: build the multi-op transaction from §3 ourselves with `stellar-xdr` (sequence number via RPC `getLedgerEntries` on the account). Either way return unsigned XDR. |
| `track_broadcast` | RPC `getTransaction(hash)`: `SUCCESS` → `Confirmed`, `FAILED` → `Failed`, `NOT_FOUND` → `Pending`. Read `amount_out` from the result meta (Soroban) or the path-payment result (classic). |
| `balance` | XLM from the account entry; issued assets from the trustline ledger entry (RPC `getLedgerEntries`), since RPC has no balances endpoint. Returns `"0"` when there is no trustline. |
| `allowance` | `u128::MAX` (no allowance model), as on Solana. |
| `execute` | Errors in Phase 1 (no server signer). |

**Extra helper outside the trait:** `trustline_status(owner, asset)` and
`build_trustline_xdr(owner, asset)`. The trait has no trustline concept, and
only Stellar needs one.

**Asset table** in `stellar.rs`: `{symbol, code, issuer, sac_contract, decimals}`
for XLM (native), USDC (Circle), EURC (Circle), AUDD (Novatti) and AQUA. Take
each issuer from the issuer's `stellar.toml` (`centre.io`, `audd.digital`, …)
at build time and pin it in code, so a look-alike asset with the same code
can never be quoted.

Unit-tested helpers: strkey encode/decode, amount ↔ stroops (7 decimals),
classic-asset ↔ SAC mapping, fee split, XDR round-trip of the fallback
transaction, and parsing a Soroswap quote fixture.

**New file** `src/api/stellar_swaps.rs`, modeled on
[solana_swaps.rs](../EpochalQuant_Bot/src/api/solana_swaps.rs) and
[solana_user_actions.rs](../EpochalQuant_Bot/src/api/solana_user_actions.rs).
The signing flow is Solana's build → sign in browser → submit, because Stellar
wallets sign XDR and return it rather than broadcasting it.

| Route | Handler | Auth |
|-------|---------|------|
| `POST /api/stellar/quote` | `get_swap_quote` | public |
| `GET /api/stellar/trustline/{owner}/{asset}` | trustline present? + XLM reserve available? | public |
| `POST /api/stellar/build/trustline` | unsigned `ChangeTrust` XDR | public |
| `POST /api/stellar/build/swap` | unsigned swap XDR (`build_wallet_calls`) | public |
| `POST /api/stellar/submit_signed_tx` | forward to RPC `sendTransaction`, record usage | public |
| `GET /api/stellar/status/{hash}` | `track_broadcast` | public |
| `GET /api/stellar/history` | `route LIKE '/api/stellar/%'` | authenticated |
| `GET /api/stellar/analytics` | same filter | authenticated |
| `POST /api/products/dex/stellar/quote` | credits-metered quote | product middleware |

Register them in [api/mod.rs](../EpochalQuant_Bot/src/api/mod.rs) next to the
Solana routes (public ~L267, authenticated ~L1278, products ~L1526).

`submit_signed_tx` must check, before forwarding, that the signed transaction
is the one we built. Compare the XDR's operations against the quote cache entry
(same source account, assets, amounts, fee payment/referral present) so the
endpoint can't be used as an open relay for arbitrary transactions.

**Small edits** — [public_trading.rs](../EpochalQuant_Bot/src/api/public_trading.rs):
`"stellar": ["XLM", "USDC", "EURC", "AUDD", "AQUA"]` in supported tokens, a
Stellar entry in `get_gas_prices` (`{ "base_fee": "0.00001", "unit": "XLM" }`),
and a `"stellar"` arm in `estimate_transaction_cost`.

### 5.2 Frontend (`EpochalQuant_Frontend`) — both brands

Everything ships to EpochalQuant (5000) and Agon Trade (8080) from the same
tree. Write user-facing brand text as the exact word `EpochalQuant` so
`scripts/apply_brand.sh` rewrites it. Chain and wallet logos are not brand
images and need no Agon counterpart.

| File | Change |
|------|--------|
| `static/stellar_wallet_bridge.js` (new) | `window.epochalStellar` over **Stellar Wallets Kit** (`@creit.tech/stellar-wallets-kit`): `isAvailable()`, `connect()` → `{address}`, `signTransaction(xdr, networkPassphrase)` → `{signedTxXdr}`. Covers Freighter, xBull, LOBSTR (WalletConnect), Albedo, Hana and others with one API. Loaded lazily like the Solana bridge. |
| `frontend/index.html` | Script tag; CSP entries for the bridge and WalletConnect if needed. |
| `frontend/src/utils/stellar_wallet.rs` (new) | wasm facade, same shape as [solana_wallet.rs](../EpochalQuant_Frontend/frontend/src/utils/solana_wallet.rs). |
| `frontend/src/pages/stellar_dashboard.rs` (new) | Connect → pick assets → quote (our fee, price impact, route venues) → **trustline check**: if missing, explain the 0.5 XLM reserve and prompt one signature for `ChangeTrust` → build swap → sign → `submit_signed_tx` → poll status. Block with a clear message when the account has too little XLM for reserves. |
| `frontend/src/app.rs` | `#[route("/stellar")]` and `#[route("/:lang/stellar")]`, as `/solana` at L653/L791. |
| `frontend/src/pages/evm_dashboard.rs`, `dashboard.rs` | Stellar in the chain switcher / embed. |
| `frontend/src/i18n.rs`, `i18n/es.json`, `i18n/pt-br.json` | `stellar.*` keys in all three languages, including the trustline and reserve explanations. |
| `frontend/src/pages/seo_landing.rs` | Stellar where Solana is listed; AUDD/stablecoin angle. |
| `backend/src/main.rs` | Proxy routes for every `/api/stellar/*` route above (pattern: `proxy_solana_quote` ~L8037). |
| `backend/src/mcp.rs` | Read-only tool `quote_stellar_swap` → `/api/products/dex/stellar/quote`. |
| `backend/agent/SKILL.md` | Document `quote_stellar_swap`. |

**Optional, separate from trading:**
[crypto_gateway.yml](../EpochalQuant_Frontend/backend/config/crypto_gateway.yml)
could accept USDC/AUDD payments on Stellar. This is a new `type: stellar` in
`crypto_payment.rs` (a memo per invoice), and it is independent of this plan.

### 5.3 Config and deploy

```bash
REFERRAL_ALLOWED_CHAINS=polygon,...,solana,stellar   # append stellar
STELLAR_RPC_URL=https://...                          # Stellar RPC (mainnet)
STELLAR_NETWORK_PASSPHRASE="Public Global Stellar Network ; September 2015"
STELLAR_HORIZON_URL=https://...                      # fallback path finding only; not SDF's public instance
SOROSWAP_API_BASE=https://api.soroswap.finance
SOROSWAP_API_KEY=sk_...                              # secret
STELLAR_FEE_ACCOUNT=G...                             # fee recipient / referralId
STELLAR_SOROSWAP_PROTOCOLS=sdex,soroswap,aqua        # add phoenix after testing
```

**One-time fee account setup:** fund `STELLAR_FEE_ACCOUNT` with XLM and add
trustlines for USDC, EURC, AUDD and AQUA. Without a trustline, fee payments in
that asset fail, and the whole swap transaction fails with them.

If the registry fails to build Stellar (for example a missing
`SOROSWAP_API_KEY`), it logs and skips the chain, so the other chains are
unaffected. Publish `frontend` and `frontend-agon` together with
`scripts/publish_images.sh`, plus the bot image.

### 5.4 Docs

- [MULTICHAIN.md](MULTICHAIN.md): row
  `| Stellar mainnet | stellar | n/a | Soroswap aggregator (SDEX, Soroswap, Aqua) + Horizon fallback | Wallet-signed XDR (Phase 1) |`
  and the env block.
- New `docs/STELLAR.md` technical reference once built, replacing this plan.

### 5.5 Testing

- **Unit:** helpers from §5.1, trustline/reserve math, and the
  `submit_signed_tx` check (a signed XDR that differs from the quote is
  rejected).
- **Integration (ignored by default):** Soroswap quote + build on testnet (the
  SDK supports `TESTNET`); fallback classic transaction on testnet via
  Friendbot-funded accounts.
- **Manual:** on mainnet, one small swap per wallet (Freighter, xBull, LOBSTR)
  on each brand's frontend, including one into an asset the wallet had no
  trustline for. Confirm the fee reaches `STELLAR_FEE_ACCOUNT`.

### 5.6 Phase 1 done when

- A user can swap XLM/USDC/EURC/AUDD/AQUA on `/stellar` on both sites with any
  of the three wallets, including when a trustline is missing.
- Our fee arrives in the same transaction for every route type used.
- The swap shows in history and analytics, and the MCP quote tool works.
- The service still works when Soroswap is down, via the fallback.

## 6. Phase 2 — bot-managed vaults (`epochal_vault`, Soroban)

### The liquidity gate

Soroban contracts **cannot trade on SDEX or classic AMM pools**; they can only
call other Soroban contracts (Soroswap, Aqua, Phoenix). Much of Stellar's AUDD
liquidity sits on the classic SDEX. So a vault that settles into AUDD may see
far worse prices than a user swapping directly.

**Go/no-go:** use the Phase 0 depth measurement. Build Phase 2 only if Soroban
AMMs can settle a typical user position (say ≥$5k AUDD↔USDC) at ≤0.5% impact.
If they can't, either settle Stellar vaults in USDC, or skip Phase 2 until
AUDD liquidity moves to Soroban.

### Contract

Soroban contracts are written in Rust (`soroban-sdk`), which is closer to the
existing Anchor program than Cairo is. New directory
`EpochalQuant_Frontend/stellar_contracts/epochal_vault`, next to
`solana_program/`:

| Solana (`epochal_swap`) | Stellar (`epochal_vault`) |
|-------------------------|---------------------------|
| `ProtocolConfig` PDA | Instance storage: `authority`, `fee_receiver`, `router` (Soroswap aggregator contract), `settlement_token` (AUDD SAC), `settlement_decimals`, optional oracle |
| `UserVault` PDA | Persistent `Map` key `(Vault, owner)` → HWM, lifetime volume, lifetime fees |
| Vault token accounts | Contract holds SAC balances; internal `(owner, token) → i128` ledger |
| `RiskConfig` PDA | Persistent key `(Risk, owner)`: max per settle, max daily loss, window, ≤8 allowed tokens |
| `deposit` / `withdraw` | `owner.require_auth()`; withdraw always open to the owner |
| `swap_via_jupiter` | `swap(owner, token_in, amount_in, min_out, token_out, distribution)`; `authority.require_auth()`; calls the aggregator; checks the realized delta |
| `settle` | Same logic as Solana: swap into AUDD, skim `fee_bps × received / 10_000`, HWM, daily-loss breaker, `MAX_FEE_BPS` cap |
| `update_risk_config` | Owner-only |
| Pyth | **Reflector**, Stellar's native oracle, if it publishes AUD/USD. Otherwise disable, as the Solana program allows for pegged settlement assets. |

The aggregator calls made by the vault use `feeBps = 0`, so the fee is charged
once, at settle. Plan for **storage TTL/rent**: persistent entries expire
unless extended, so `deposit`/`settle` should extend the owner's entries, and
the bot should run a periodic `extend_ttl` sweep for idle vaults.

### Bot side

- `StellarSigner` in [signer.rs](../EpochalQuant_Bot/src/web3/chains/signer.rs):
  ed25519 key from `S…` strkey (`ed25519-dalek`).
- `StellarChain::execute`: operator-signed `InvokeHostFunction` →
  `simulateTransaction` (resource fee) → sign → `sendTransaction`.
- `src/api/stellar_state.rs` (read vault/risk via `getLedgerEntries`),
  `stellar_user_actions.rs` (unsigned XDR for deposit/withdraw/risk updates),
  `stellar_treasury.rs` (index contract events via RPC `getEvents`, persisted
  to Postgres; note that RPC keeps only a short event window, so the indexer
  must run continuously).
- Env: `STELLAR_OPERATOR_SECRET`, `EPOCHAL_VAULT_CONTRACT`,
  `STELLAR_SETTLEMENT_TOKEN`.

**Agent:** `EpochalQuant_Agent/src/stellar_tools.rs` with the same five tools as
[solana_tools.rs](../EpochalQuant_Agent/src/solana_tools.rs).

**Frontend:** vault panel on `/stellar`, reusing the bridge's
`signTransaction`.

**Before mainnet:** testnet deployment, a `soroban-sdk` test suite matching the
Anchor tests, and an external audit.

## 7. Risks

| Risk | Mitigation |
|------|------------|
| Horizon end-of-life | Horizon is used only for fallback path finding, from a non-SDF provider. If it disappears, fallback falls back to SDEX-only quotes through Soroswap. |
| Soroswap API outage or terms change | Classic fallback (§3); `SOROSWAP_API_BASE` configurable; fixture tests on quote parsing. |
| Look-alike assets (same code, different issuer) | Pinned issuer + SAC address per asset; never accept user-supplied issuers in Phase 1. |
| Users stuck on reserves/trustlines | Explicit pre-checks and plain-language UI copy in all three languages. |
| `submit_signed_tx` used as an open relay | Verify the signed XDR matches the built quote before forwarding. |
| AUDD liquidity is on classic, not Soroban | Phase 2 go/no-go gate (§6). |
| Vault contract bug | Audit, per-vault risk limits, always-available owner withdraw. |

## 8. Decisions needed

1. **Fee rate:** existing tier `volume_fee_bps` unchanged? (Proposed: yes.)
2. **Positioning:** present `/stellar` as a stablecoin/AUDD rail rather than a
   general DEX? (Proposed: yes; it matches where Stellar's liquidity is.)
3. **Phase 2 settlement asset:** AUDD if the §6 gate passes, else USDC.
4. **Stellar crypto payments** in `crypto_gateway.yml`: separate project,
   worth doing? (Cheap, and it fits the AUDD story.)
5. **Order vs Starknet:** if AUDD is the strategic priority (grant, partners),
   build Stellar Phase 1 first. The two plans are independent apart from the
   shared `build_wallet_calls` method.
