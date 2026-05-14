# Multi-chain Configuration

This is the operator's reference for the chains EpochalQuant trades on, the
environment variables that wire them up, and where each piece of code
expects what.

The platform supports seven EVM chains plus Solana. Construction is
env-driven via `ChainRegistry::from_env()`
([web3/chains/mod.rs](EpochalQuant_Bot/src/web3/chains/mod.rs)). Adding a
new EVM chain is config-only; non-EVM families take a new `Chain` impl.

## At a glance

| Chain | `chain` name | EVM id | Quote source(s) | Execution path |
|-------|--------------|--------|-----------------|----------------|
| Ethereum mainnet | `ethereum` | 1 | Direct DEX + 1inch + 0x | `SwapPerformance.sol` |
| BSC | `bsc` | 56 | Direct DEX + 1inch + 0x | `SwapPerformance.sol` |
| Polygon PoS | `polygon` | 137 | Direct DEX + 1inch + 0x | `SwapPerformance.sol` |
| Optimism | `optimism` | 10 | Direct DEX + 1inch + 0x | `SwapPerformance.sol` |
| Arbitrum One | `arbitrum` | 42161 | Direct DEX + 1inch + 0x | `SwapPerformance.sol` |
| Base | `base` | 8453 | Direct DEX + 1inch + 0x | `SwapPerformance.sol` |
| Avalanche C-Chain | `avalanche` | 43114 | Direct DEX + 1inch | `SwapPerformance.sol` |
| Solana mainnet-beta | `solana` | n/a | Jupiter v6 | `epochal_swap` Anchor program |

## Required env vars (per chain)

Each EVM chain reads `REFERRAL_*__<UPPERCASE_NAME>` and
`ALLOWANCE_*__<UPPERCASE_NAME>`. The substitution is automatic; e.g. for
Polygon you set `REFERRAL_RPC_HTTP__POLYGON`.

### Common (registry)

```env
# Comma-separated list of chains the bot will instantiate at startup.
# Names that fail construction are logged and skipped, so a single
# misconfigured chain doesn't gate the others.
REFERRAL_ALLOWED_CHAINS=polygon,ethereum,bsc,arbitrum,optimism,base,avalanche,solana
```

### Per EVM chain

```env
REFERRAL_CHAIN_ID__POLYGON=137
REFERRAL_RPC_HTTP__POLYGON=https://polygon-rpc.com
REFERRAL_PRIVATE_RPC_HTTP__POLYGON=                 # optional Alchemy/QuickNode
REFERRAL_OWNER_PRIVATE_KEY__POLYGON=0x...           # bot owner key (hex)
ALLOWANCE_SPENDER_ADDRESS__POLYGON=0x...            # deployed Swap.sol
ALLOWANCE_TOKENS__POLYGON=[{"symbol":"USDC","address":"0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359","decimals":6}, ...]
ONCHAIN_MAX_GAS_PRICE_GWEI__POLYGON=50              # optional, default 50
ONCHAIN_SLIPPAGE_TOLERANCE__POLYGON=0.005           # optional, default 0.5%
```

Repeat for each `<CHAIN>` in `REFERRAL_ALLOWED_CHAINS`. Refer to
[chain_config.rs](EpochalQuant_Bot/src/web3/chain_config.rs) for the full
list of supported keys.

### External aggregators (optional but recommended)

```env
ONEINCH_API_KEY=...        # https://portal.1inch.dev — covers all 7 EVM chains
ZEROX_API_KEY=...          # https://dashboard.0x.org   — covers 6 (no Avalanche)
```

If neither key is set, `SwapAggregator` falls back silently to direct-DEX +
bridge-token quoting. Setting one or both adds those vendors to the route
picker; the same scoring (`select_best_route`) ranks vendor and native
candidates side by side.

### Solana

EpochalQuant on Solana is **asset-agnostic**: a deployment registers
one settlement asset (AUDD by default; any SPL stablecoin works) at
`initialize_protocol` time. Any swap whose output mint matches that
settlement asset routes through the Anchor program's `settle`
instruction (profit-above-HWM fee, optional Pyth oracle). Any other
output mint routes through `swap_via_jupiter` without a fee. See
[SOLANA.md](SOLANA.md) for the full architecture and
[AUDD_GRANT.md](AUDD_GRANT.md) for the AUDD-deployment grant pitch.

```env
SOLANA_RPC_HTTP=https://api.mainnet-beta.solana.com
EPOCHAL_SWAP_PROGRAM_ID=<deployed program id>
JUPITER_PROGRAM_ID=JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4
SOLANA_OWNER_SECRET_KEY=<base58 64-byte secret OR JSON array>
SOLANA_FEE_RECEIVER=<wallet pubkey; settlement-ATA derived from this>

# Settlement-asset configuration. Defaults to AUDD on mainnet, but any
# SPL mint works — the program is asset-agnostic.
SOLANA_SETTLEMENT_MINT=AUDDttiEpCydTm7joUMbYddm72jAWXZnCpPZtDoxqBSw
SOLANA_SETTLEMENT_SYMBOL=AUDD
SOLANA_SETTLEMENT_DECIMALS=6
SOLANA_SETTLEMENT_PRICE_UPDATE_ACCOUNT=<Pyth PriceUpdateV2 account>

# Optional MEV-protected execution via Jito bundles.
JITO_ENABLED=1
JITO_BLOCK_ENGINE_URL=https://mainnet.block-engine.jito.wtf/api/v1/bundles
JITO_TIP_LAMPORTS=10000
```

Notes:

* `SOLANA_OWNER_SECRET_KEY` missing → `quote()` still works, `execute()`
  bails with a clear error.
* `SOLANA_FEE_RECEIVER` and `SOLANA_SETTLEMENT_PRICE_UPDATE_ACCOUNT`
  are required only when the *output* mint is the settlement mint.
  Non-settlement trades route through the no-fee path and don't need
  them.
* For oracle-backed deployments (e.g. AUDD with Pyth `FX.AUD/USD`),
  the operator must keep the `PriceUpdateV2` account fresh (≤ 60 s by
  default). For USD-pegged deployments where the on-chain feed id is
  zero, the price update account isn't read.
* Deprecated env aliases `SOLANA_AUDD_MINT` and
  `SOLANA_AUD_USD_PRICE_UPDATE_ACCOUNT` are still honoured for
  backwards compatibility but new deployments should use the
  `SOLANA_SETTLEMENT_*` names.

## Smart-contract deploy

### EVM (Polygon and 6 others)

Each EVM chain takes one deployment of three contracts: `ChainlinkPriceFeed`,
`SwapPerformance`, `SwapNoFee`. Per-chain Chainlink aggregator addresses,
USDT/USDC, and heartbeats are seeded at deploy time from JSON config:

```bash
cd EpochalQuant_Frontend/trading_bot_smart_contract
CHAIN=polygon forge script script/Swap.s.sol --rpc-url $RPC --broadcast
```

Configs live in [trading_bot_smart_contract/script/config/](EpochalQuant_Frontend/trading_bot_smart_contract/script/config/);
add a new chain by dropping a new `<chain>.json` and running the script
with `CHAIN=<chain>`.

After deploy, set `ALLOWANCE_SPENDER_ADDRESS__<CHAIN>` to the deployed
`SwapPerformance` address.

### Solana (`epochal_swap` Anchor program)

```bash
cd EpochalQuant_Frontend/solana_program
anchor build
anchor deploy --provider.cluster mainnet
```

After deploy:
1. Replace the `declare_id!` placeholder in `programs/epochal_swap/src/lib.rs`
   with the deployed program id and re-deploy if needed.
2. Update `Anchor.toml`'s `[programs.mainnet]` block.
3. Set `EPOCHAL_SWAP_PROGRAM_ID` in your env.
4. Run `initialize_protocol(fee_receiver, jupiter_program, settlement_mint,
   settlement_decimals, settlement_pyth_feed_id, settlement_pyth_max_staleness_secs)`
   once per environment to seed the singleton config PDA. For an AUDD
   deployment, `settlement_mint` is `AUDDttiEpCydTm7joUMbYddm72jAWXZnCpPZtDoxqBSw`,
   `settlement_decimals` is `6`, and `settlement_pyth_feed_id` is the Pyth
   `FX.AUD/USD` raw feed id. For a USD-pegged stablecoin deployment, pass
   `[0u8; 32]` as the feed id to skip the oracle.

See [solana_program/README.md](EpochalQuant_Frontend/solana_program/README.md)
for the full setup.

## Performance-fee model

Both EVM and Solana use the inverted tier ladder defined in
[api/billing_tiers.rs](EpochalQuant_Bot/src/api/billing_tiers.rs):

| Tier (DB int) | Name | Fee bps | Fee % |
|---|---|---|---|
| 0 | Starter  | 1990 | 19.9% |
| 1 | Basic    | 1690 | 16.9% |
| 2 | Pro      | 1390 | 13.9% |
| 3 | Advanced |  990 |  9.9% |
| 4 | VIP      |  590 |  5.9% |
| 5 | Fund     |  290 |  2.9% |
| 6+ | Enterprise / negotiated | (admin-set) | varies |

The bot resolves a user's tier off-chain, looks up the bps via
`performance_fee_bps_for_tier()`, and passes it to `Chain::execute()` via
`ExecuteRequest.fee_bps`. The on-chain contract caps it at 2000 bps so a
misconfigured operator can't exceed 20%.
