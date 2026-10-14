# Starknet Trading — Implementation Plan

Status: proposal (2026-09-28). Nothing here is built yet.

This plan adds Starknet as a trading chain alongside the seven EVM chains and
Solana described in [MULTICHAIN.md](MULTICHAIN.md). It follows the Solana
integration ([SOLANA.md](SOLANA.md)) wherever that makes sense and says where
Starknet has to differ.

## 1. Summary

Starknet ships in two phases.

| Phase | What users get | New on-chain code | Rough size |
|-------|----------------|-------------------|------------|
| **1. Wallet swaps** | Quote and swap any Starknet token from the dashboard, signed in the user's own wallet. Our volume fee is taken on-chain by AVNU in the same transaction. | None | ~2 weeks |
| **2. Bot-managed vaults** | Parity with Solana's `epochal_swap`: the user deposits into a vault, the bot trades inside it under the user's on-chain risk limits, and the fee is taken at settle. | Cairo contract `epochal_vault` + audit | ~5–6 weeks + audit |

Phase 1 stands on its own. Only start Phase 2 after Phase 1 volume shows that
users want bot-managed trading on Starknet.

## 2. Background: how Starknet differs from what we already run

- **Every account is a smart contract.** A user's address is their account
  contract, not a public key. Wallets (Ready/Argent X, Braavos) sign with their
  own schemes, so the server never builds signatures for users. The browser
  hands a list of **calls** to the wallet, and the wallet signs and broadcasts
  them.
- **Transactions are multicalls.** One transaction carries an ordered list of
  `{contractAddress, entrypoint, calldata}`. An `approve` and a swap go in the
  same atomic transaction, so there is no separate allowance step like on EVM.
- **Everything is a felt.** Addresses and calldata are field elements
  (< 2^251). A `u256` amount is two felts (`low`, `high`). The same address can
  appear with or without leading zeros, so normalize every address to
  `0x` + 64 lowercase hex before comparing or storing it.
- **Gas is paid in STRK** (v3 transactions). AVNU also runs a paymaster that
  can sponsor gas. It is optional and not in scope for Phase 1.
- **Operator key.** Phase 2 needs the bot operator to hold a *deployed*
  account contract (address + signing key), not just a keypair.

## 3. Liquidity source: AVNU

AVNU is Starknet's main aggregator. It routes across Ekubo, JediSwap, 10KSwap,
Nostra and others, which plays the same role as Jupiter on Solana. The
endpoints were checked against docs.avnu.fi on 2026-09-28:

| Step | Call | Notes |
|------|------|-------|
| Quote | `GET https://starknet.api.avnu.fi/swap/v3/quotes` | `sellTokenAddress`, `buyTokenAddress`, `sellAmount` (**hex**), `takerAddress`, `size` (1–5), `integratorFees` (bps as a string, e.g. `"30"`), `integratorFeeRecipient`, `integratorName`. The response includes `quoteId`, `buyAmount` (already net of all fees), `fee{avnuFees, integratorFees, …Bps}`, `routes[]`, `gasFees` (STRK, hex), `priceImpact` (bps), `expiry`. |
| Build | `POST https://starknet.api.avnu.fi/swap/v3/build` | `{quoteId, takerAddress, slippage (0–1), includeApprove}` → `{chainId, calls[]}`. The `calls[]` array is what the wallet executes. |

Integrator fees are transferred to `integratorFeeRecipient` **on-chain in the
swap transaction**. That is why Phase 1 needs no contract: the fee is enforced
by AVNU's exchange contract, not by our server.

To confirm in the Phase 0 spike:
- The intro page shows `/v3/swap/quotes` but the API reference shows
  `/swap/v3/quotes`. Use whichever one responds.
- Whether AVNU takes its own fee on top of ours. The `avnuFees` field suggests
  it does, so the UI should show both fees.
- Rate limits and whether an API key is needed at our volume. Neither is
  documented.
- Whether a Sepolia endpoint exists for integration tests.

## 4. Phase 0 — spike (2–3 days)

Throwaway code under `EpochalQuant_Bot/examples/starknet_probe.rs`:

1. From Rust, get a real mainnet quote with `integratorFees=30` and build the
   calls for a test wallet.
2. Execute those calls from a funded test account using
   [`starknet-rs`](https://github.com/xJonathanLEI/starknet-rs) (crates
   `starknet`, `starknet-crypto`). Confirm on Voyager/Starkscan that the fee
   arrived at the recipient in the same transaction.
3. From a bare HTML page, pass the same `calls[]` to Ready/Argent X and Braavos
   via `get-starknet` and confirm both sign and broadcast.

Exit criteria: the fee lands on-chain, both wallets work, and the API paths and
limits are confirmed. If the fee does not land, stop and re-plan, because
Phase 1 depends on it.

## 5. Phase 1 — wallet swaps (non-custodial, no contract)

### 5.1 Bot (`EpochalQuant_Bot`)

**Dependencies** (`Cargo.toml`): `starknet` (providers + core types) for reads
and felt/u256 handling. Phase 1 does not sign anything server-side.

**Chain abstraction** — [web3/chains/mod.rs](../EpochalQuant_Bot/src/web3/chains/mod.rs):
- Add `ChainKind::Starknet`.
- Add `pub mod starknet;` and a `"starknet"` arm in
  `ChainRegistry::build_chain`.
- `UnsignedTx` is EVM-shaped (`to`/`data`/`value`/`gas_limit`/`chain_id`) and
  cannot hold a multicall. Add a new trait method rather than changing that
  struct:
  ```rust
  /// Wallet-ready call list for chains whose wallets execute multicalls
  /// (Starknet). Default errors, like `build_unsigned_tx`.
  async fn build_wallet_calls(&self, _req: &ExecuteRequest) -> Result<serde_json::Value>
  ```
  This leaves every EVM and Solana caller untouched.

**New file** `src/web3/chains/starknet.rs` → `StarknetChain`:

| Trait method | Implementation |
|--------------|----------------|
| `kind` / `name` | `ChainKind::Starknet` / `"starknet"` |
| `quote` | AVNU `/quotes` with `integratorFees = fee_bps`, `integratorFeeRecipient = STARKNET_FEE_RECIPIENT`, `integratorName = STARKNET_INTEGRATOR_NAME`. Map the best quote into `Quote`; `raw` holds `{quoteId, expiry, sellToken, buyToken}`. |
| `build_wallet_calls` | AVNU `/build` with `includeApprove: true`; returns `calls[]` unchanged. Rejects if `expiry` has passed. |
| `track_broadcast` | `starknet_getTransactionReceipt`; map `ACCEPTED_ON_L2`/`ACCEPTED_ON_L1` → `Confirmed`, `REVERTED` → `Failed`, not found → `Pending`. Read `amount_out` from the AVNU `Swap` event in the receipt. |
| `balance` | ERC-20 `balance_of` via `starknet_call`, joining the (low, high) result into a u256 decimal string. |
| `allowance` | ERC-20 `allowance` against the AVNU exchange address (informational only, since approve is bundled). |
| `execute` | Errors in Phase 1: there is no server-side signer. Phase 2 implements it. |

Small helpers, each with unit tests: address normalization, `u256` ↔ (low,
high), decimal ↔ hex amounts, and parsing a fixture AVNU quote.

The fee comes from `ExecuteRequest.fee_bps`, resolved by
`api::billing_tiers::volume_fee_bps_for_tier` exactly as it is for Solana, so
tier pricing stays in one place.

**New file** `src/api/starknet_swaps.rs`, modeled on
[solana_swaps.rs](../EpochalQuant_Bot/src/api/solana_swaps.rs) and reusing its
quote-id cache pattern:

| Route | Handler | Auth |
|-------|---------|------|
| `POST /api/starknet/quote` | `get_swap_quote` | public (same as Solana) |
| `POST /api/starknet/build/swap` | `build_swap_calls` → `{calls, quote_id, expires_at}` | public |
| `POST /api/starknet/track` | `{tx_hash, quote_id}` → `track_broadcast`, records usage | public |
| `GET /api/starknet/status/{tx_hash}` | receipt status | public |
| `GET /api/starknet/history` | `route LIKE '/api/starknet/%'` | authenticated |
| `GET /api/starknet/analytics` | same filter | authenticated |
| `POST /api/products/dex/starknet/quote` | product/credits-metered quote | product middleware, as for Solana |

Register them in [api/mod.rs](../EpochalQuant_Bot/src/api/mod.rs) next to the
Solana routes (public block ~L267, authenticated ~L1278, products ~L1526).

**Small edits** — [public_trading.rs](../EpochalQuant_Bot/src/api/public_trading.rs):
add `"starknet": ["STRK", "ETH", "USDC", "USDT", "WBTC"]` to the supported
tokens, a Starknet entry in `get_gas_prices` (unit STRK), and a
`"starknet"` arm in `estimate_transaction_cost`.

**Token list:** keep a fixed map of symbol → address in `starknet.rs` for the
five tokens above. Check the USDC address at build time: Starknet has had both
bridged USDC and Circle's native USDC, and we should quote the native one.

### 5.2 Frontend (`EpochalQuant_Frontend`) — both brands

Per the two-brand setup, all of this ships to EpochalQuant (5000) and Agon
Finance (8080) from the same tree. Write user-facing brand text as the exact
word `EpochalQuant` so `scripts/apply_brand.sh` rewrites it. Chain and wallet
logos are not brand images, so they need no Agon counterpart.

| File | Change |
|------|--------|
| `static/starknet_wallet_bridge.js` (new) | `window.epochalStarknet` with `isAvailable()`, `connect()` → `{address}`, `execute(calls)` → `{transactionHash}`. Wraps `get-starknet` so Ready/Argent X and Braavos both work; loaded lazily like the Solana bridge. |
| `frontend/index.html` | Script tag for the bridge; add its CDN origin to the CSP if needed. |
| `frontend/src/utils/starknet_wallet.rs` (new) | wasm facade, same shape as [solana_wallet.rs](../EpochalQuant_Frontend/frontend/src/utils/solana_wallet.rs). |
| `frontend/src/pages/starknet_dashboard.rs` (new) | Connect → pick tokens → quote (show AVNU fee and our fee separately, price impact, gas in STRK) → build → `execute` in the wallet → poll `/track`. |
| `frontend/src/app.rs` | `#[route("/starknet")]` and `#[route("/:lang/starknet")]`, like `/solana` at L653/L791. |
| `frontend/src/pages/evm_dashboard.rs`, `dashboard.rs` | Add Starknet to the chain switcher / embed next to Solana. |
| `frontend/src/i18n.rs`, `i18n/es.json`, `i18n/pt-br.json` | New `starknet.*` keys in all three languages. |
| `frontend/src/pages/seo_landing.rs` | Mention Starknet where Solana is listed. |
| `backend/src/main.rs` | Proxy routes for every `/api/starknet/*` route above (pattern: `proxy_solana_quote` ~L8037). |
| `backend/src/mcp.rs` | Read-only tool `quote_starknet_swap` → `/api/products/dex/starknet/quote`, schema matching the Solana one. |
| `backend/agent/SKILL.md` | Document `quote_starknet_swap` next to `quote_solana_swap`. |

### 5.3 Config and deploy

New env vars (Bot container in `docker-compose.dokploy.yml`):

```bash
REFERRAL_ALLOWED_CHAINS=polygon,...,solana,starknet   # append starknet
STARKNET_RPC_URL=https://...                          # mainnet JSON-RPC (v0.8+)
STARKNET_CHAIN_ID=SN_MAIN
AVNU_API_BASE=https://starknet.api.avnu.fi
AVNU_API_KEY=                                         # only if Phase 0 shows it's needed
STARKNET_FEE_RECIPIENT=0x...                          # our fee account (a deployed account contract)
STARKNET_INTEGRATOR_NAME=EpochalQuant
```

If construction fails (for example a missing `STARKNET_FEE_RECIPIENT`), the
registry already logs the error and skips the chain, so a misconfigured
Starknet cannot take the other chains down.

Publish `frontend` and `frontend-agon` together with
`scripts/publish_images.sh`, plus the bot image.

### 5.4 Docs

- [MULTICHAIN.md](MULTICHAIN.md): add a row
  `| Starknet mainnet | starknet | n/a | AVNU v3 | Wallet multicall (Phase 1) |`
  and the env-var block.
- New `docs/STARKNET.md` technical reference once built, replacing this plan.

### 5.5 Testing

- **Unit:** address normalization, u256 splitting, hex amounts, quote fixture
  parsing, receipt status mapping, and the fee recipient/bps being passed
  through to the AVNU query.
- **Integration (ignored by default, like the other live probes):** real quote
  + build against AVNU; `track_broadcast` against a known mainnet swap hash.
- **Manual:** one small real swap per wallet (Ready/Argent X, Braavos) on each
  brand's frontend, checking that the fee lands on `STARKNET_FEE_RECIPIENT` and
  that history/analytics show it.

### 5.6 Phase 1 done when

- A user can swap on `/starknet` on both sites with either wallet.
- Our fee arrives on-chain in the same transaction, at the user's tier rate.
- The swap shows in `/api/starknet/history`, and the MCP quote tool works.

## 6. Phase 2 — bot-managed vaults (`epochal_vault`, Cairo)

Only needed if we want bots trading on users' behalf on Starknet, as on
Solana.

**Why a contract:** without one, the bot would need the user's key or
wallet-specific session keys. Session-key support differs between wallets and
cannot enforce our risk limits or fee, so a vault contract is the reliable
path.

**Contract** (Cairo 2 / Scarb, new directory `EpochalQuant_Frontend/starknet_contracts/epochal_vault`,
next to `solana_program/`), mirroring
[state.rs](../EpochalQuant_Frontend/solana_program/programs/epochal_swap/src/state.rs):

| Solana (`epochal_swap`) | Starknet (`epochal_vault`) |
|-------------------------|----------------------------|
| `ProtocolConfig` PDA | Contract storage: `authority`, `fee_receiver`, `avnu_exchange`, `settlement_token`, `settlement_decimals`, optional Pyth feed |
| `UserVault` PDA | `Map<owner, VaultState>` (HWM, lifetime volume, lifetime fees) |
| Per-mint vault token accounts | Contract holds tokens; `Map<(owner, token), u256>` internal balances |
| `RiskConfig` PDA | `Map<owner, RiskConfig>` (max per settle, max daily loss, window, ≤8 allowed tokens) |
| `deposit` / `withdraw` | Same; user-called; withdraw always allowed to owner |
| `swap_via_jupiter` | `swap_via_avnu(owner, token_in, amount_in, min_out, token_out, routes)` — authority-only, calls AVNU's exchange, checks the realized balance delta ≥ `min_out` |
| `settle` | Same logic: swap into the settlement token, skim `fee_bps × received / 10_000` to `fee_receiver`, advance HWM, apply the daily-loss breaker, enforce `MAX_FEE_BPS` |
| `update_risk_config` | Owner-only |
| `update_jupiter_program` | `update_avnu_exchange` (authority-only) |
| Anchor events | `SwapExecuted`, `Settled`, `Deposited`, `Withdrawn` events |

Pass `integratorFees = 0` on the AVNU routes the vault executes, so the fee is
charged only once, by our contract at settle.

**Bot side:**
- `StarknetSigner` in [signer.rs](../EpochalQuant_Bot/src/web3/chains/signer.rs)
  wrapping a `starknet-rs` `SingleOwnerAccount` (operator account address +
  key).
- `StarknetChain::execute` → operator multicall to `swap_via_avnu` / `settle`.
- `src/api/starknet_state.rs` (read vault/risk via `starknet_call`),
  `starknet_user_actions.rs` (return `calls[]` for deposit/withdraw/risk
  updates that the user signs), and `starknet_treasury.rs` (index events via
  `starknet_getEvents`, persisted to Postgres from the start, which fixes the
  gap SOLANA.md lists for Solana).
- New env vars: `STARKNET_OPERATOR_ADDRESS`, `STARKNET_OPERATOR_PRIVATE_KEY`,
  `EPOCHAL_VAULT_CONTRACT`, `STARKNET_SETTLEMENT_TOKEN`.

**Agent** — [solana_tools.rs](../EpochalQuant_Agent/src/solana_tools.rs) →
`starknet_tools.rs` with the same five tools (treasury, quote, settle, read
vault, update risk config).

**Frontend:** vault panel on `/starknet` (deposit, withdraw, risk config,
lifetime stats), reusing the bridge's `execute(calls)`.

**Before mainnet:** Sepolia deployment, a snforge test suite matching the Anchor
tests, and an external audit. The vault holds user funds, so do not skip the
audit.

## 7. Risks

| Risk | Mitigation |
|------|------------|
| AVNU is a single point of failure for quotes | Phase 1 accepts it (Solana depends on Jupiter the same way). Later: Fibrous as a fallback quote source. |
| AVNU changes its API or fee terms | `AVNU_API_BASE` is configurable; quote parsing is covered by fixture tests. |
| Address/felt formatting bugs | One normalization helper, used everywhere, with tests. |
| Thin liquidity on long-tail tokens | Start with the five-token list; show price impact prominently. |
| Vault contract bug (Phase 2) | Audit, per-vault risk limits, and a withdraw path that the owner can always use. |

## 8. Decisions needed

1. **Fee rate:** use the existing tier `volume_fee_bps` unchanged? (Proposed: yes.)
2. **Settlement asset for Phase 2:** native USDC. AUDD does not appear to be on
   Starknet.
3. **Gas sponsorship:** use AVNU's paymaster for new users? (Proposed: not in
   Phase 1; revisit, possibly with Starknet Foundation gas grants.)
4. **Phase 2 go/no-go:** decide after about 30 days of Phase 1 volume.
