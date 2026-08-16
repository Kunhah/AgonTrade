# shellcheck shell=bash
#
# Asset-graph verification for the frontend image. Sourced by publish_images.sh (which runs
# it before every push) and by verify_web_asset_graph.sh (ad-hoc audits).
#
# Verifies against the FINAL image, not the builder stage. That distinction is the point:
# the 2026-07-23 outage was created by a `cp` in the Dockerfile that dropped wasm-bindgen's
# snippets/ *after* a successful build. Everything compiled; only the shipped layer was
# wrong. A builder-stage check would have passed it.
#
# The runtime image is debian:bookworm-slim (no python3, no node), so we extract the
# parseable artifacts and analyse them on the publish host.

# verify_frontend_asset_graph <image-ref> [expect-mode]
#
# expect-mode is "wasmpack" | "dx" | "" (skip the shape assertion). Note it only ADDS an
# assertion -- it never subtracts one. There is deliberately no value that skips the graph
# walk. See the comment on the call site in publish_images.sh.
verify_frontend_asset_graph() {
  local image="$1"
  local expect_mode="${2:-}"
  local root_dir="${ROOT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"

  command -v python3 >/dev/null 2>&1 || {
    echo "ERROR: asset-graph gate requires python3 on the publish host (stdlib only)." >&2
    echo "       Refusing to publish an unverified frontend bundle." >&2
    return 1
  }

  local work
  work="$(mktemp -d -t eq-assetgraph-XXXXXX)"
  # shellcheck disable=SC2064
  trap "rm -rf '$work'" RETURN
  mkdir -p "$work/tree"

  echo "  Asset graph: extracting /web-dist from $image ..."

  # 1. Full inventory of what actually ships.
  if ! docker run --rm --entrypoint /bin/sh "$image" -lc \
        'cd /web-dist && find . -type f | sed "s|^\./||"' > "$work/inventory.txt"; then
    echo "ERROR: asset-graph gate could not list /web-dist in $image" >&2
    return 1
  fi
  if [[ ! -s "$work/inventory.txt" ]]; then
    echo "ERROR: asset-graph gate found /web-dist empty in $image" >&2
    return 1
  fi

  # 2. Extract only the parseable artifacts (HTML/JS/WASM). Skips images, fonts and the
  #    .br/.gz siblings, which together are the bulk of the ~200MB tree.
  if ! docker run --rm --entrypoint /bin/sh "$image" -lc \
        'cd /web-dist && find . -type f \( -name "*.html" -o -name "*.js" -o -name "*.wasm" \) \
           ! -name "*.br" ! -name "*.gz" -print0 | tar -cf - --null -T -' \
       | tar -xf - -C "$work/tree"; then
    echo "ERROR: asset-graph gate could not extract HTML/JS/WASM from $image" >&2
    return 1
  fi

  local args=(
    --tree        "$work/tree"
    --inventory   "$work/inventory.txt"
    --routes      "$root_dir/scripts/web_routes.json"
    --backend-src "$root_dir/EpochalQuant_Frontend/backend/src/main.rs"
  )
  [[ -n "$expect_mode" ]] && args+=(--expect-mode "$expect_mode")

  if ! python3 "$root_dir/scripts/verify_web_asset_graph.py" "${args[@]}"; then
    echo "" >&2
    echo "The built image references assets it does not contain. A browser would fail the" >&2
    echo "static import, abort module evaluation, and render a dead page that still looks" >&2
    echo "like it loaded. Refusing to publish $image." >&2
    return 1
  fi
}
