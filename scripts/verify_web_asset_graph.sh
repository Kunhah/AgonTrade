#!/usr/bin/env bash
# Audit any frontend image's asset graph without rebuilding it.
#
#   scripts/verify_web_asset_graph.sh docker.io/kunhah/epochalquant-frontend:stable
#   scripts/verify_web_asset_graph.sh <image> dx     # assert it is a split build
#
# Exits non-zero if the shipped bundle references anything that is not servable.
# publish_images.sh calls the same logic inline before every push; this wrapper exists so
# you can check an already-published image (e.g. before promoting :previous to :stable).
set -euo pipefail

IMAGE="${1:-}"
EXPECT_MODE="${2:-}"
[[ -n "$IMAGE" ]] || { echo "usage: $0 <image-ref> [wasmpack|dx]" >&2; exit 2; }

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/scripts/lib/asset_graph.sh"

verify_frontend_asset_graph "$IMAGE" "$EXPECT_MODE"
