# AgonTrade on Solana — Technical Reference

This document explains how the Solana side of AgonTrade works, in
plain language. It's the engineering reference; the grant pitch lives in
[AUDD_GRANT.md](AUDD_GRANT.md).

The Solana implementation is **asset-agnostic**. It can be deployed
against any settlement asset — AUDD (the first production deployment),
or any other SPL stablecoin (USDC, USDT, EURC, …) the operator chooses.
"AUDD" doesn't appear anywhere in the program logic; it's just one
preset constant.

---

## 1. The big picture

```
            ┌──────────────────────┐
            │    User's Wallet     │
            │   (holds tokens)     │
            └──────────┬───────────┘
                       │ deposit
                       ▼
            ┌──────────────────────┐
            │     User Vault       │   ← on-chain account managed by program
            │  (program-owned)     │
            └──────────┬───────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
  swap_via_jupiter   settle      withdraw
  (no fee)        (HWM fee)
```

A user deposits their tokens. The program's vault holds them. The bot
operator (a permissioned key) issues swap instructions on the user's
behalf. Performance fees are taken **only** when the user closes a
position back into the deployment's settlement asset (e.g. AUDD).

---

## 2. What each thing is, in plain language

### Vault
A vault is a user's personal trading account on Solana. It's an
on-chain data record (a "PDA" — program-derived address) that the
program controls. The user's deposited tokens sit in token accounts
owned by this vault — not in the user's wallet, not in the bot's
wallet. Only the program can move them.

### Settlement asset
The currency a user "cashes out" into when they want to realise gains.
For an Australian-fiat deployment, this is AUDD. For a USD deployment,
it could be USDC. The settlement asset is configured **once per
deployment**, at protocol initialization. To support a different
stablecoin, you deploy a fresh instance of the program.

### High-water mark (HWM)
The user's all-time peak balance, denominated in the settlement asset.
The program only takes a performance fee when the user *exceeds* this
peak. If they break even or lose, fee is zero. HWM advances after
profitable settlements (post-fee), never on losses.

### Performance fee
A percentage of profit (not gross output) that the protocol skims when
the user settles. Capped on-chain at 20%. Per-user tier rates resolved
off-chain (Starter 19.9% → Fund 2.9%); the bot passes the resolved
rate as `fee_bps`.

### Risk config
A user-controlled on-chain record that gates trading:
- max settlement-asset value of any single settle
- max settlement-asset cumulative loss in 24 h (resets daily)
- mint allowlist (≤ 8 mints; settlement mint always allowed)

The bot operator cannot touch this — only the user signs changes.

### Pyth oracle (optional)
A price feed from Pyth Network. For deployments where the settlement
asset isn't USD-pegged (like AUDD ↔ USD), the program reads the rate
on every settle so reports/events carry the realised price. For
USD-pegged deployments (USDC, USDT) the operator passes a zero feed-id
and the program skips the read entirely.

### Jupiter
Solana's leading DEX aggregator. The program never picks a swap path
itself — the bot fetches the best route from Jupiter v6 off-chain, and
the program forwards Jupiter's calldata via CPI (cross-program
invocation). The program's job is the bookkeeping (HWM, fee, events,
risk gates), not the routing.

### Jito (optional MEV protection)
A separate transaction submission path that bypasses the public
mempool. When `JITO_ENABLED=1`, every trading transaction gets a tip
instruction appended (atomic with the trade) and is submitted as a
single-tx bundle. Falls back to plain RPC `send_and_confirm` when
disabled.

---

## 3. The Anchor program — `epochal_swap`

[Source code](AgonTrade_Frontend/solana_program/programs/epochal_swap/src/)

### Accounts (PDAs)

| PDA | Seeds | Purpose |
|---|---|---|
| `ProtocolConfig` | `[b"protocol-config"]` | Singleton. Authority, fee receiver, Jupiter program id, settlement asset config (mint, decimals, optional Pyth feed). |
| `UserVault` | `[b"user-vault", user.key()]` | Per-user state. HWM, lifetime settlement-asset volume, lifetime fees. |
| `RiskConfig` | `[b"risk-config", vault.key()]` | Per-vault user-owned risk policy. |
| `vault-authority` | `[b"vault-authority", vault.key()]` | Signing PDA for token-account moves. |

### Instructions

| Name | Caller | What it does |
|---|---|---|
| `initialize_protocol(fee_receiver, jupiter_program, settlement_mint, settlement_decimals, settlement_pyth_feed_id, settlement_pyth_max_staleness_secs)` | deployer | One-shot. Creates the singleton config. To register a new settlement asset, deploy a fresh instance of the program. |
| `initialize_user_vault` | user | Creates the user's `UserVault` and `RiskConfig` PDAs in one transaction with permissive defaults (no risk caps). |
| `deposit(amount)` | user | SPL transfer from the user's ATA into the program-owned vault account. |
| `withdraw(amount)` | user | SPL transfer back to the user's ATA. |
| `swap_via_jupiter(amount_in, min_amount_out, jupiter_data)` | bot | CPIs Jupiter v6 from inside the vault. Verifies `min_amount_out`. Allowlist-gates both `mint_in` and `mint_out`. **No fee.** Emits `SwapExecuted`. |
| `relay_swap(amount_in, min_amount_out, jupiter_data)` | user | Stateless, no-vault, no-fee Jupiter relay. The user signs the outer tx; the program CPIs Jupiter from the user's own ATAs. Parallel to EVM `SwapNoFee`. Emits `RelaySwapExecuted`. |
| `settle(amount_in, min_amount_out, fee_bps, jupiter_data)` | bot | CPIs Jupiter to swap into the settlement mint. Optionally reads Pyth, computes profit-above-HWM in settlement-asset units, skims fee, advances HWM. Emits `Settled`. |
| `update_risk_config(max_position_per_settle, max_daily_loss, allowed_mints)` | user | Adjust the user's on-chain risk policy. Resets the daily-loss counter as a side-effect. |
| `update_jupiter_program(new_program)` | bot | Re-point Jupiter program id after a Jupiter upgrade. |

### Events

`SwapExecuted` and `Settled` are emitted as Anchor events on every
trade. Indexers consume them. The `Settled` event includes the realised
settlement/USD price so off-chain accounting (tax reporting) doesn't
need to query a separate oracle.

### The settle handler — the most important code path

When a user wants to close a position into the settlement asset:

1. Validate `fee_bps ≤ 2000` (20% cap)
2. Validate Jupiter program identity matches `ProtocolConfig`
3. Validate vault has enough balance of `mint_in`
4. Allowlist check on `mint_in` (output is settlement mint, always allowed)
5. **Pyth read** — only if `settlement_pyth_feed_id` is non-zero. Fails
   if the price update is stale (default ceiling: 60 s)
6. Snapshot the settlement-asset balance before the swap
7. Forward Jupiter's calldata via `invoke_signed`
8. Reload the settlement balance, compute the delta
9. Reject if delta < `min_amount_out`
10. Risk-config: reject if delta > `max_position_per_settle`
11. **Profit math**: `profit = max(0, balance_after − HWM)`. Fee = `profit × fee_bps / 10_000`. Users under HWM pay zero fee.
12. Daily-loss circuit breaker: reset window if 24h elapsed; if balance
    decreased, add the loss to `daily_loss_consumed`; reject if total
    breaches the cap
13. Transfer fee (if non-zero) to the fee receiver's settlement ATA
14. **HWM advance**: `new_hwm = max(prior_hwm, balance_after − fee)`. The
    `max` ensures HWM never regresses
15. Update lifetime counters on the vault
16. Emit `Settled` with prior HWM, new HWM, profit, fee, fee_bps,
    realised price

### Why fees realise only on settle (not on swap)

If we charged on every Jupiter hop, a multi-hop strategy would get
bled by N × fee instead of 1 × fee. By moving fees to settlement, the
user pays the protocol exactly when they realise settlement-asset
profit and exactly on the settlement-asset profit (not on transient
stablecoin rotations or position-management swaps).

---

## 4. The bot integration — [solana.rs](AgonTrade_Bot/src/web3/chains/solana.rs)

Implements the project's chain-agnostic `Chain` trait so the rest of
the bot doesn't know it's talking to Solana. Two main methods:

### `quote()`
Hits Jupiter `/quote` with `input_mint`, `output_mint`, `amount`, and
`slippage_bps`. Returns the route and stashes the raw Jupiter response
under `Quote.raw.jupiter_quote` for `execute()` to round-trip.

### `execute()`
The dispatch logic — chooses between two on-chain instructions based
on the output mint:

```
output mint == settlement_mint  →  settle             (HWM fee + optional Pyth)
output mint != settlement_mint  →  swap_via_jupiter   (no fee, just min_out)
```

Each instruction has a different account ordering. The bot builds the
right account list, encodes the right Borsh-formatted instruction
data, and then submits.

### Submission paths

Two paths, picked by env:

- **`JITO_ENABLED=1`**: append a tip instruction (paid by the bot
  signer) to the trade transaction, sign, post as a length-1 bundle to
  Jito's block engine. Tip + trade are atomic — a failed swap also
  fails the tip, so we never bleed lamports.
- **`JITO_ENABLED=0` (default)**: regular RPC `send_and_confirm`.

---

## 4b. Bot HTTP surface

Everything the user dashboard needs sits behind two thin Rust modules
on the bot side:

| Endpoint | Module | Purpose |
|---|---|---|
| `GET  /api/v1/solana/treasury` | [solana_treasury.rs](AgonTrade_Bot/src/api/solana_treasury.rs) | Public counters: total settled volume, fees, profit. |
| `GET  /api/solana/config` | [solana_state.rs](AgonTrade_Bot/src/api/solana_state.rs) | Deployment metadata: settlement mint, decimals, fee receiver, Pyth status. |
| `GET  /api/solana/presets` | [solana_state.rs](AgonTrade_Bot/src/api/solana_state.rs) | Known stablecoin presets (AUDD today; USDC/USDT can be added). |
| `GET  /api/solana/vault/{owner}` | [solana_state.rs](AgonTrade_Bot/src/api/solana_state.rs) | Read a user's `UserVault` PDA — HWM, lifetime volume + fees. |
| `GET  /api/solana/risk_config/{owner}` | [solana_state.rs](AgonTrade_Bot/src/api/solana_state.rs) | Read a user's `RiskConfig` PDA — caps + allowlist. |
| `POST /api/solana/build/init_vault` | [solana_user_actions.rs](AgonTrade_Bot/src/api/solana_user_actions.rs) | Build an unsigned `initialize_user_vault` tx. |
| `POST /api/solana/build/deposit` | [solana_user_actions.rs](AgonTrade_Bot/src/api/solana_user_actions.rs) | Build an unsigned `deposit` tx. |
| `POST /api/solana/build/withdraw` | [solana_user_actions.rs](AgonTrade_Bot/src/api/solana_user_actions.rs) | Build an unsigned `withdraw` tx. |
| `POST /api/solana/build/update_risk_config` | [solana_user_actions.rs](AgonTrade_Bot/src/api/solana_user_actions.rs) | Build an unsigned `update_risk_config` tx. |
| `POST /api/solana/build/relay_swap` | [solana_user_actions.rs](AgonTrade_Bot/src/api/solana_user_actions.rs) | Fetch a Jupiter route and build an unsigned `relay_swap` tx (no vault, no fee). |
| `POST /api/solana/submit_signed_tx` | [solana_user_actions.rs](AgonTrade_Bot/src/api/solana_user_actions.rs) | Forward a wallet-signed tx to the chain. |
| `POST /api/solana/quote` | existing | Get a Jupiter quote (bot-side dispatch). |
| `POST /api/solana/swap` | existing | Execute a quote via `swap_via_jupiter` or `settle` depending on output mint. |

The build/submit split is "build → sign in the browser → submit". The
bot never sees the user's private key — the wallet adapter (Phantom,
Backpack, Solflare, …) signs the base64-encoded unsigned transaction,
and the dashboard POSTs the signed blob back to `/submit_signed_tx`.

## 4c. Frontend dashboard — `/solana`

[pages/solana_dashboard.rs](AgonTrade_Frontend/frontend/src/pages/solana_dashboard.rs)
is the user-facing page that surfaces every Solana feature in one
screen. Four panels:

1. **Deployment** — what the program is configured to settle into.
   Settlement asset symbol + mint, fee receiver, program id, Pyth
   feed status ("FX.AUD/USD" or "Oracle disabled").
2. **Public treasury** — four cards showing total settled volume, fees
   collected, realised profit, total swaps. Same numbers anyone can
   pull from `/api/v1/solana/treasury`.
3. **Your vault** — paste any Solana wallet pubkey to see its HWM,
   lifetime volume, lifetime fees, and risk policy (max position, daily
   loss, allowlist size). Read-only inspector — wallet doesn't need to
   be connected.
4. **Actions** — forms that build unsigned transactions for
   `initialize_user_vault`, `deposit`, `withdraw`. The user signs in
   their wallet adapter; the page submits the signed tx back.
5. **Quick swap (no fee)** — a separate panel inside Actions that calls
   `relay_swap` for one-off Jupiter swaps with no vault and no fee.
   The user picks input/output mints + amount; the bot fetches the
   Jupiter route; the wallet signs and broadcasts. Parallels the EVM
   `SwapNoFee` flow.

Route: `/solana` (auto-language) or `/:lang/solana`. Nav link appears
in the top bar when the user is logged in, and as a sidebar entry in
the account dropdown.

### 4d. Wallet adapter integration

The action panel uses a real Solana wallet adapter — Phantom,
Backpack, or Solflare. Two layers make this work:

* **[solana_wallet_bridge.js](AgonTrade_Frontend/static/solana_wallet_bridge.js)**
  — small JS shim loaded by `index.html`. Detects the installed
  wallet, lazy-loads `@solana/web3.js` from a pinned CDN URL on first
  use, and exposes `window.epochalSolana.{isAvailable, connect,
  signAndSend, signOnly}`.
* **[utils/solana_wallet.rs](AgonTrade_Frontend/frontend/src/utils/solana_wallet.rs)**
  — wasm-bindgen Rust facade. Calls into the JS bridge via
  `js_sys::Reflect`, awaits the returned Promises, and parses the
  results into typed `ConnectResult` / `SignAndSendResult` structs
  with `serde-wasm-bindgen`.

Full flow when the user clicks **Deposit** in the dashboard:

```
1. Page calls POST /api/solana/build/deposit
   → bot returns { unsigned_tx_base64, vault_pda, … }

2. Page calls solana_wallet::sign_and_send(unsigned_tx_base64)
   → wasm → window.epochalSolana.signAndSend(b64)
   → bridge deserializes via @solana/web3.js (VersionedTransaction
     first, then legacy Transaction as fallback)
   → bridge calls provider.signAndSendTransaction(tx)
   → wallet pops confirm UI, signs, broadcasts via its own RPC
   → returns { signature }

3. Page displays the signature and a Solscan link.
```

The bot never sees the user's private key. The dashboard never has to
understand instruction encoding. The browser wallet is the only thing
that holds keys, and the JS bridge is ~110 lines.

For deployments that want the bot to broadcast (so the treasury
indexer never misses a tx), the bridge also exposes a `signOnly`
variant that returns the signed transaction as base64, which the
dashboard POSTs to `/api/solana/submit_signed_tx`. The current default
is `signAndSend` because it has better UX (the wallet shows the
confirmation immediately).

## 5. The treasury indexer — [solana_treasury.rs](AgonTrade_Bot/src/api/solana_treasury.rs)

Reads `SwapExecuted` and `Settled` events from the program's logs,
aggregates atomic counters, and exposes them at:

```
GET /api/v1/solana/treasury
```

Sample response (AUDD-settled deployment):

```json
{
  "settlement_symbol": "AUDD",
  "settlement_decimals": 6,
  "swaps_executed": 1234,
  "settles_executed": 567,
  "total_settlement_volume": "12345.678901",
  "total_settlement_fees":   "123.456789",
  "total_settlement_profit": "234.567890",
  "raw": {
    "total_settlement_volume_raw": 12345678901,
    "total_settlement_fees_raw":   123456789,
    "total_settlement_profit_raw": 234567890
  }
}
```

The endpoint is unauthenticated by design — it's the public proof of
activity that grant programs and stablecoin issuers care about.

The current implementation aggregates in-process (atomic counters).
Production will subscribe to the program log stream and persist each
event to Postgres so counters survive restarts and are query-able.

---

## 6. The agent toolset — [solana_tools.rs](AgonTrade_Agent/src/solana_tools.rs)

Exposes 5 OpenAI/Anthropic-shaped function-calling tools so an LLM
agent can interact with the Solana side conversationally:

| Tool | Status |
|---|---|
| `get_solana_treasury` | Wired end-to-end. |
| `quote_solana_swap` | Forwards to bot's `/api/solana/quote`. |
| `execute_solana_settle` | Forwards to bot's `/api/solana/swap`. |
| `read_user_vault` | Schema in place; bot endpoint pending. |
| `update_risk_config` | Schema in place; bot endpoint pending. |

---

## 7. Environment variables

```env
# Required
SOLANA_RPC_HTTP=https://api.mainnet-beta.solana.com
EPOCHAL_SWAP_PROGRAM_ID=<deployed program id>
SOLANA_OWNER_SECRET_KEY=<base58 64-byte secret OR JSON array>

# Settlement-asset configuration. Defaults to AUDD on mainnet, but any
# SPL mint works.
SOLANA_SETTLEMENT_MINT=AUDDttiEpCydTm7joUMbYddm72jAWXZnCpPZtDoxqBSw
SOLANA_SETTLEMENT_SYMBOL=AUDD       # for human-friendly endpoint output
SOLANA_SETTLEMENT_DECIMALS=6
SOLANA_FEE_RECEIVER=<wallet pubkey; settlement-ATA derived>
SOLANA_SETTLEMENT_PRICE_UPDATE_ACCOUNT=<Pyth PriceUpdateV2 account>

# Jupiter
JUPITER_PROGRAM_ID=JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4

# Optional MEV protection
JITO_ENABLED=1
JITO_BLOCK_ENGINE_URL=https://mainnet.block-engine.jito.wtf/api/v1/bundles
JITO_TIP_LAMPORTS=10000

# Deprecated aliases (still honoured for backwards compatibility)
SOLANA_AUDD_MINT=...                 # use SOLANA_SETTLEMENT_MINT instead
SOLANA_AUD_USD_PRICE_UPDATE_ACCOUNT=... # use SOLANA_SETTLEMENT_PRICE_UPDATE_ACCOUNT
```

`SOLANA_SETTLEMENT_PRICE_UPDATE_ACCOUNT` and `SOLANA_FEE_RECEIVER` are
required only when the *output* mint of a trade is the settlement
mint. Non-settlement trades take the no-fee `swap_via_jupiter` path
and don't need them.

---

## 8. Adding a new stablecoin

1. **Add a preset** (optional but conventional). In
   [state.rs::presets](AgonTrade_Frontend/solana_program/programs/epochal_swap/src/state.rs):
   ```rust
   pub mod usdc {
       use anchor_lang::prelude::Pubkey;
       pub const MAINNET_MINT: Pubkey = anchor_lang::solana_program::pubkey!(
           "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
       );
       pub const DECIMALS: u8 = 6;
       // USDC is USD-pegged → no Pyth feed needed.
       // Use presets::PYTH_FEED_ID_DISABLED instead.
   }
   ```
2. **Deploy a fresh instance of the program** (separate program id —
   one settlement mint per deployment).
3. **Run `initialize_protocol`** with the new mint, its decimals, and
   either a real Pyth feed id or `PYTH_FEED_ID_DISABLED` (`[0u8; 32]`)
   to skip the oracle.
4. **Set the bot's env** to point at the new deployment:
   `EPOCHAL_SWAP_PROGRAM_ID`, `SOLANA_SETTLEMENT_MINT`,
   `SOLANA_SETTLEMENT_SYMBOL`, etc.

For USD-pegged stablecoins (USDC, USDT) the Pyth read is unnecessary
and the `SOLANA_SETTLEMENT_PRICE_UPDATE_ACCOUNT` env var can be set to
any pubkey — the on-chain handler skips the read when the configured
feed id is the disabled sentinel.

---

## 9. Deploy checklist

1. Replace the placeholder `declare_id!` in
   [lib.rs](AgonTrade_Frontend/solana_program/programs/epochal_swap/src/lib.rs)
   with the real deployed program id.
2. `anchor build && anchor deploy --provider.cluster devnet` first;
   then mainnet after audit.
3. Run `initialize_protocol` once per environment with the right
   settlement-asset arguments.
4. For oracle-backed deployments, stand up a Pyth receiver worker that
   posts `update_price_feeds` for the configured feed every
   ~30 s — that keeps the `PriceUpdateV2` account fresh.
5. Set the bot env (`EPOCHAL_SWAP_PROGRAM_ID`, `SOLANA_SETTLEMENT_*`,
   `SOLANA_FEE_RECEIVER`, etc.) and start.

---

## 9b. Solana Perps (perpetual futures on Solana)

Added 2026-12-08. "Solana Perps" is the app's name for the perpetual markets of
Pacifica, a third-party order-book exchange on Solana. AgonTrade does not run
the exchange: markets, matching and custody are Pacifica's. The id in data,
credentials and config is `pacifica`.

**Research (AgonTrade_Arbitrage).** The funding screener reads the venue through
its public API: 80 perpetual markets with hourly funding, the SOL-USDC spot
market, order-book prices for the 12 largest markets and up to 4000 hours of
funding history per market for the carry replay. The funding page has a "Solana
only" filter and lists turned-down routes with the reason. Details and replay
results: [CARRY.md](../AgonTrade_Arbitrage/CARRY.md), section 7.

**Trading (AgonTrade_Bot and AgonTrade_Arbitrage).** Both services have an
order adapter for the venue:

- Bot: [brokers/pacifica.rs](../AgonTrade_Bot/src/brokers/pacifica.rs)
  (`BrokerType::Pacifica`), so a user's bot can trade a Solana perp like any
  other futures venue.
- Arbitrage: [exchanges/pacifica.rs](../AgonTrade_Arbitrage/exchanges/pacifica.rs)
  (`ExchangeType::Pacifica`), so the carry manager can use it as its perp leg.

**Where it is in the app.**

- Dashboard → Markets group → Markets → **Solana Perps**: every market with
  price, hourly funding, funding annualized, 24h volume and spread, and a
  "Create bot" button that opens the bot form on that market. Deep link:
  `/dashboard?tab=markets&view=solana-perps`. Rows come from
  `GET /api/v1/solana-perps/markets` on the arbitrage service, which serves
  the funding screener's latest read, so the view costs the venue nothing.
- Dashboard → Account group → Connections → **Solana wallet**: the connect
  panel. The same panel appears in the bot form when the venue is picked.
- Dashboard → Trade group → Arbitrage → Scanners → Funding (advanced mode):
  the carry research. The arbitrage terminal is mounted inside the dashboard
  workspace; `/dashboard?tab=arbitrage&screen=funding#scanners` opens it, and
  the standalone `/arbitrage` page still works.

**Connecting (no API key to paste).**

1. The user deposits USDC at Pacifica from their Solana wallet. An account
   exists there only after the first deposit.
2. `POST /api/brokers/pacifica/agent/prepare` generates a new keypair (the
   "agent") and returns the text the wallet must sign.
3. The wallet signs that text (`signMessage`; nothing goes on-chain, no fee).
4. `POST /api/brokers/pacifica/agent/confirm` checks the signature, sends the
   binding to Pacifica and stores the credential in the vault: `api_key` is the
   wallet address, `secret_key` is the agent's secret key.

Code: [api/pacifica_agent.rs](../AgonTrade_Bot/src/api/pacifica_agent.rs) and
`components/solana_perps_connect.rs` in the frontend.

**What the agent key can do.** It signs orders, cancels, leverage and margin
changes for that one account. The wallet's own key never leaves the wallet, and
both adapters refuse a key whose address is the account itself. Unlike a
Hyperliquid agent, Pacifica's API also accepts an agent signature on a
withdrawal request; the request has an amount and no destination, so it pays
USDC to the account's own wallet and nowhere else. Neither adapter calls it.
Two-factor authentication at Pacifica makes every withdrawal need a code.

**Verified on the test network, 2026-12-08.** Pacifica's test network runs on
Solana devnet with test funds. Against a throwaway account there:

- Setup: test dollars minted from the venue's devnet faucet, deposited, and an
  agent key bound with the same message and request the connect screen sends.
- Bot adapter: market buy and sell filled, a limit order rested and cancelled,
  a stop order rested and cancelled, an order was found by its client id, and
  in spot mode a sell with nothing held was refused without opening a short.
- Arbitrage adapter: an immediate-or-cancel limit under the market filled
  nothing and was not left resting; an IOC short and its cover both filled.

Rerun with the ignored tests (they hard-code the test network):
`cargo test --lib pacifica_testnet -- --ignored --nocapture` in AgonTrade_Bot
and `cargo test --lib pacifica_exchange_testnet -- --ignored --nocapture` in
AgonTrade_Arbitrage. Both read `PACIFICA_TEST_ACCOUNT` and
`PACIFICA_TEST_AGENT_KEY`; the Bot reads them from its `.env`.
`pacifica_testnet_fund_and_bind` sets up a new test account from a devnet
keypair file.

**Not yet verified.**

- The connect screen in a browser with a real wallet extension, and a bot
  started from the app trading through it. Both need a deploy.
- Anything on the main network.
- Fees are not reported per order; the balance reflects them.
- Not built: the venue's spot market as a tradable leg, a quote stream (quotes
  are polled), and an in-app deposit.

**Limits.** Without an API config key the venue allows 100 request credits a
minute per server address, shared by all users. Set `PACIFICA_API_CONFIG_KEY`
to raise it.

## 10. Known gaps (Tier 2/3 follow-ups)

- **Persistence** of the treasury indexer (currently in-process atomic
  counters). Subscribe to logs via `solana_client::pubsub_client`,
  persist to Postgres.
- **`read_user_vault` and `update_risk_config` HTTP endpoints** so the
  agent's write-path tools become operational.
- **Direct Phoenix / Drift / Kamino integration** alongside Jupiter
  aggregation, so the deployment isn't sole-sourced on Jupiter.
- **HWM cost-basis edge case**: if a user deposits new settlement-
  asset funds without re-baselining HWM, the daily-loss accounting can
  under-count. Conservative on fees (fine for users) but worth flagging.
