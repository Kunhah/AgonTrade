# Prompt: make the on-chain swap contract fee-less + multi-chain, wire the Rust bot, deploy on Polygon

Paste everything below the line into a fresh Claude Code session running in the target project.

---

You are working in a crypto trading SaaS that has (a) Solidity swap contracts built with **Foundry** (a `trading_bot_smart_contract` dir with `SwapNoFee.sol`, a performance-fee variant `SwapPerformance.sol`/`Swap.sol`, a `libs/SwapTokens.sol` DEX library, a `Referral.sol`, deploy scripts under `script/`, configs under `script/config/`), and (b) a **Rust bot** that calls the swap contract on-chain (look for a `web3`/`chains` module with a `swap_contract.rs`, a `chain_config.rs`, and an EVM chain impl).

Do the following. Investigate first with the repo's actual file layout — names/paths may differ from mine; adapt. Build/test after each phase. Don't deploy anything to mainnet until the final step, and never commit a private key.

## 1. Make the trading contract fee-less and operator-gated
- In `SwapNoFee.sol`: drop the `ReferralSystem` inheritance and inherit `Ownable` directly; `constructor() Ownable(msg.sender)`. Gate the swap entrypoint (`BatchSwap`) with `onlyOwner` so only the backend operator can submit. Keep it custody-safe (it pulls user funds via their ERC20 allowance).
- Add a working `rescueTokens(address token)` (`onlyOwner`) that sweeps a stray balance (native when `token==0`, else the ERC20) to a protocol/treasury address, with an event. A correct swap leaves a zero balance, so this is dust insurance only. (Watch for: low-level `.call{value:}("")` needs the `(bool ok,)=...; require(ok)` form; use `IERC20(token).balanceOf(...)`, not `token.balanceOf`.)

## 2. Make it work on ANY EVM chain (not hardcoded to one chain)
- `libs/SwapTokens.sol` currently hardcodes router addresses as `constant`s for one chain. Remove them. Change each swap helper to take the router as a parameter: `UniswapV3(address router, ...)` and a single generic `UniswapV2(address router, ...)` that serves Uniswap V2 / SushiSwap / QuickSwap / PancakeSwap / any V2 fork (they share the `swapExactTokensForTokens` ABI). Curve (pool in calldata) and Aggregator (router in calldata) are already chain-agnostic. Revert with a clear error if a passed router is `address(0)`. Remove any per-chain `chainid` requires (e.g. Pancake-only-on-BSC).
- `SwapNoFee.sol` holds the routers as **constructor `immutable`s** (cheapest gas — embedded in bytecode, no SLOAD) and passes the right one per DEX in its dispatch. Same bytecode runs on every chain; only the deploy-time router config differs. A DEX whose router is `address(0)` cleanly reverts.
- Update the deploy script to read routers per chain from `script/config/swapnofee-<chain>.json` (5 router addresses; use `0x0` for DEXes not on that chain). Add a `swapnofee-polygon.json` with that chain's real routers. Ensure `foundry.toml` has `fs_permissions = [{ access = "read", path = "./script/config" }]` if the script uses `vm.readFile`.

## 3. Delete the abandoned performance-fee variant
The fee variant shares the old hardcoded-router `SwapTokens` API and will no longer compile after step 2, and the product no longer charges an on-chain fee. Delete `SwapPerformance.sol`, the `Swap.sol` re-export, its deploy script, its tests, and any `Unused/` swap files. Keep things that compile standalone (price feed, Referral, mocks). Confirm `forge build` is green and `forge test` passes (the fee-variant tests disappear with the files).

## 4. Align the Rust bot's ABI to the fee-less contract
- The bot's `swap_contract.rs` likely encodes a 2-arg `BatchSwap(swaps, feeBpsPerSwap)` (the fee variant). `SwapNoFee.BatchSwap` takes ONE arg. Drop the fee arg everywhere: the inline ABI JSON, the `batch_swap`/`single_swap`/`encode_*` method signatures and their `(swap_structs,)` tokenization, all call sites, and the ABI-shape unit test (now 1 input).

## 5. Rip out the now-dead EVM performance-fee plumbing (carefully)
- In the EVM swaps API module, remove the performance-fee coupling: drop the `billing_tiers` import and any `USER_PERFORMANCE_FEE_BPS`-style const; set EVM `ExecuteRequest.fee_bps` to `0`; source response `fee_bps` honestly (0); stop advertising a performance fee in any "supported chains/info" endpoint.
- **Gotcha**: the `ExecuteRequest.fee_bps` / `Quote.fee_bps` types are likely SHARED with a Solana chain impl that DOES take a real on-chain fee. Do NOT delete those shared types/fields — only stop the EVM path from populating them. Leave the SaaS off-chain billing model, fund fees, and backtest `broker_fee_bps` untouched (unrelated).

## 6. Move per-chain bot config from env vars to a YAML file
- Replace the env-var-per-chain loading in `chain_config.rs` with a checked-in `config/chains.yaml` (chain_id, rpc, swap_contract, tokens, gas cap, slippage), compiled in via `include_str!` and parsed once. Keep the public API of the config struct identical so callers don't change. The ONLY value that stays in env is the secret operator key (e.g. `REFERRAL_OWNER_PRIVATE_KEY__<CHAIN>`), plus an optional private-RPC override. Add a `serde_yaml` dep if missing. Add a test that the YAML parses.
- **Docker gotcha**: `include_str!` needs the file in the build context. If the Dockerfile copies `src/` but not `config/`, add `COPY config ./config` to every build stage that copies `src` (and confirm `.dockerignore` doesn't exclude it). Otherwise the image build fails with "couldn't read .../config/chains.yaml".

## 7. One-command deploy + wire (Polygon)
Write a shell script that: reads the deployer key from an env var (never hardcode it), builds, **preflights the deployer's POL balance and aborts if too low**, deploys `SwapNoFee` on Polygon via the forge script, parses the deployed address from the broadcast JSON, writes it into `config/chains.yaml` (`polygon.swap_contract` only — don't clobber other chains), exports the ABI from the build artifact to a file, and verifies on-chain owner + code size. Print the remaining manual step (set the operator key env var). Run it to confirm build + preflight work; it should fail cleanly if the wallet is unfunded. Only actually broadcast once the Polygon wallet is funded (gas there can spike to hundreds of gwei → a deploy can cost ~0.5–1.5 POL).

## Throughout
- After each phase: `forge build` + `forge test` for contracts, `cargo build --lib` (+ targeted tests) for the bot.
- Keep gas minimal (immutables over storage, no redundant balance sweeps).
- Report what you changed, what you deliberately left (and why), and any blockers (e.g. an unfunded wallet).
