#!/usr/bin/env bash
#
# Deploy the chain-agnostic SwapNoFee contract on Polygon and wire the deployed
# address into everything that consumes it — in one command.
#
# What it does:
#   1. Builds the contracts.
#   2. Preflight: derives the deployer/operator address from $OPERATOR_PK and
#      checks it has enough POL on Polygon (fails fast if unfunded).
#   3. Deploys SwapNoFee on Polygon with that chain's DEX routers
#      (script/config/swapnofee-polygon.json).
#   4. Extracts the deployed address from the broadcast artifact.
#   5. Writes it into the bot's config/chains.yaml (polygon.swap_contract).
#   6. Exports the canonical SwapNoFee ABI to the bot's config/swapnofee.abi.json
#      (the bot's inline BatchSwap ABI is already the 1-arg, fee-less shape).
#   7. Verifies on-chain owner + code, prints the next manual step.
#
# Usage:
#   OPERATOR_PK=0x<deployer_private_key> ./scripts/deploy_swapnofee_polygon.sh
#
# Optional env:
#   POLYGON_RPC   JSON-RPC endpoint (default: https://polygon-bor-rpc.publicnode.com)
#   MIN_POL       Minimum POL balance required to proceed (default: 0.3)
#
set -euo pipefail

CHAIN=polygon
CHAIN_ID=137
RPC="${POLYGON_RPC:-https://polygon-bor-rpc.publicnode.com}"
MIN_POL="${MIN_POL:-0.3}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONTRACT_DIR="$REPO_ROOT/EpochalQuant_Frontend/trading_bot_smart_contract"
CHAINS_YAML="$REPO_ROOT/EpochalQuant_Bot/config/chains.yaml"
ABI_OUT="$REPO_ROOT/EpochalQuant_Bot/config/swapnofee.abi.json"

: "${OPERATOR_PK:?Set OPERATOR_PK to the deployer/operator private key (0x...)}"

command -v forge >/dev/null || { echo "forge not found (install foundry)"; exit 1; }
command -v cast  >/dev/null || { echo "cast not found (install foundry)";  exit 1; }

cd "$CONTRACT_DIR"

echo "==> Building contracts"
forge build >/dev/null 2>&1 || { echo "build failed:"; forge build; exit 1; }

DEPLOYER="$(cast wallet address --private-key "$OPERATOR_PK")"
echo "==> Deployer / operator: $DEPLOYER"

echo "==> Preflight: checking POL balance on $CHAIN ($RPC)"
BAL_WEI="$(cast balance "$DEPLOYER" --rpc-url "$RPC")"
ENOUGH="$(python3 -c "print(1 if int('$BAL_WEI') >= float('$MIN_POL')*1e18 else 0)")"
BAL_POL="$(python3 -c "print(f'{int(\"$BAL_WEI\")/1e18:.6f}')")"
echo "    balance: $BAL_POL POL (need >= $MIN_POL)"
if [ "$ENOUGH" != "1" ]; then
  echo "ERROR: $DEPLOYER has $BAL_POL POL on Polygon (chain $CHAIN_ID); fund it first." >&2
  exit 1
fi

echo "==> Deploying SwapNoFee on $CHAIN"
GP_FLAG=()
if [ -n "${GAS_PRICE_GWEI:-}" ]; then
  GP_WEI="$(python3 -c "print(int(float('$GAS_PRICE_GWEI')*1e9))")"
  GP_FLAG=(--with-gas-price "$GP_WEI")
  echo "    pinning gas price to $GAS_PRICE_GWEI gwei (forge's auto-estimate over-pads on Polygon)"
fi
CHAIN=$CHAIN forge script script/SwapNoFee.s.sol:SwapNoFeeScript \
  --rpc-url "$RPC" --private-key "$OPERATOR_PK" --broadcast "${GP_FLAG[@]}"

BROADCAST="broadcast/SwapNoFee.s.sol/$CHAIN_ID/run-latest.json"
ADDR="$(python3 -c "
import json
d=json.load(open('$BROADCAST'))
tx=next(t for t in d['transactions'] if t.get('contractName')=='SwapNoFee' and t.get('transactionType')=='CREATE')
print(tx['contractAddress'])
")"
ADDR="$(cast to-checksum "$ADDR")"
echo "==> Deployed SwapNoFee at $ADDR"

echo "==> Wiring polygon.swap_contract in $CHAINS_YAML"
python3 - "$CHAINS_YAML" "$ADDR" <<'PY'
import re, sys
path, addr = sys.argv[1], sys.argv[2]
lines = open(path).read().split("\n")
in_polygon = False
done = False
for idx, line in enumerate(lines):
    # chain keys live one level under `chains:` at 2-space indent (e.g. "  polygon:")
    if re.match(r"^  [A-Za-z0-9_-]+:\s*$", line):
        in_polygon = line.strip() == "polygon:"
    elif in_polygon and not done and re.match(r"^    swap_contract:\s*", line):
        lines[idx] = f'    swap_contract: "{addr}"'
        done = True
if not done:
    sys.exit("polygon.swap_contract not found in chains.yaml")
open(path, "w").write("\n".join(lines))
print(f"    set polygon.swap_contract = {addr}")
PY

echo "==> Exporting SwapNoFee ABI to $ABI_OUT"
python3 -c "
import json
abi = json.load(open('out/SwapNoFee.sol/SwapNoFee.json'))['abi']
json.dump(abi, open('$ABI_OUT','w'), indent=2)
open('$ABI_OUT','a').write('\n')
print(f'    wrote {len(abi)} ABI entries')
"

echo "==> On-chain verification"
echo "    owner:    $(cast call "$ADDR" 'owner()(address)' --rpc-url "$RPC")"
echo "    codesize: $(cast codesize "$ADDR" --rpc-url "$RPC") bytes"

cat <<EOF

Done. SwapNoFee live on Polygon at:
  $ADDR

Next (manual, secret): set the operator key the bot signs with:
  REFERRAL_OWNER_PRIVATE_KEY__POLYGON=<the deployer key>

The bot reads polygon.swap_contract from chains.yaml (now wired) and uses the
1-arg BatchSwap ABI. Rebuild/redeploy the bot image to pick up chains.yaml.
EOF
