#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG=${IMAGE_TAG:-}
ROLLBACK_TAG=${ROLLBACK_TAG:-previous}
STABLE_TAG=${STABLE_TAG:-stable}

SERVICES=${SERVICES:-frontend,backend,agent,telegram,discord,arbitrage}

NO_CACHE=${NO_CACHE:-0}
VERIFY_FRONTEND=${VERIFY_FRONTEND:-1}
USE_BUILDX=${USE_BUILDX:-auto}
PUSH_LATEST=${PUSH_LATEST:-1}
MIN_FREE_MB=${MIN_FREE_MB:-4096}
CARGO_INCREMENTAL=${CARGO_INCREMENTAL:-0}
# Opt-in: run up to N builds concurrently (0 = serial, preserves legacy behavior).
# Builds are independent (separate buildkit cache ids per Dockerfile), so parallel
# runs avoid lock contention. Logs are captured per-service and replayed on completion.
PARALLEL_BUILDS=${PARALLEL_BUILDS:-0}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/scripts/lib/docker_bootstrap.sh"

root_sha="$(git -C "$ROOT_DIR" rev-parse --short=8 HEAD 2>/dev/null || echo "nogit")"
timestamp_utc="$(date -u +%Y%m%d-%H%M%S)"

if [[ -z "$IMAGE_TAG" ]]; then
  IMAGE_TAG="${timestamp_utc}-${root_sha}"
fi

frontend_image=${EPOCHALQUANT_FRONTEND_IMAGE:-docker.io/kunhah/epochalquant-frontend:latest}
backend_image=${EPOCHALQUANT_BACKEND_IMAGE:-docker.io/kunhah/epochalquant-backend:latest}
agent_image=${EPOCHALQUANT_AGENT_IMAGE:-docker.io/kunhah/epochalquant-agent:latest}
telegram_image=${EPOCHALQUANT_TELEGRAM_IMAGE:-docker.io/kunhah/epochalquant-telegram:latest}
discord_image=${EPOCHALQUANT_DISCORD_IMAGE:-docker.io/kunhah/epochalquant-discord:latest}
arbitrage_image=${EPOCHALQUANT_ARBITRAGE_IMAGE:-docker.io/kunhah/epochalquant-arbitrage:latest}

die() {
  echo "ERROR: $*" >&2
  exit 1
}

ensure_docker_running

# Disk safety check (unchanged)
if [[ "$MIN_FREE_MB" =~ ^[0-9]+$ ]] && [[ "$MIN_FREE_MB" -gt 0 ]]; then
  free_kb="$(df -Pk / | awk 'NR==2 {print $4}')"
  free_mb="$((free_kb / 1024))"
  (( free_mb < MIN_FREE_MB )) && die "low disk: ${free_mb}MB"
fi

DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-1}"
[[ "$DOCKER_BUILDKIT" == "1" ]] || die "BuildKit is required by the optimized Dockerfiles. Set DOCKER_BUILDKIT=1."
docker buildx version >/dev/null 2>&1 || die "Docker Buildx is required for BuildKit cache mounts. Install the docker buildx plugin before publishing these images."
export DOCKER_BUILDKIT

# Quick post-build sanity check that catches the "binary built fine but
# is silently corrupted" class of bug (e.g. double-stripped Rust binaries
# that produce empty `docker logs` and a restart loop). For each Rust
# service we know the entrypoint binary and the first line it prints
# unconditionally on boot. Run it with a short timeout, capture output,
# and fail the publish if the binary produces nothing or is suspiciously
# small.
#
# Tunables per call (passed via env to avoid sprawling positional args):
#   SMOKE_BIN          path inside the image of the binary to invoke
#   SMOKE_MIN_BYTES    minimum acceptable size; corrupted Rust bins are <1MB
#   SMOKE_TIMEOUT_SECS how long to wait for output before treating as silent
## Returns 0 on pass, non-zero on fail. Does NOT call `die` so callers
## can decide to retry (e.g. invalidate the cache and rebuild). Final
## fatal exit, if any, is the caller's job.
smoke_test_image() {
  local image="$1"
  local bin_path="$2"
  local min_bytes="${3:-1048576}" # 1 MiB
  local timeout_secs="${4:-5}"

  echo "  Smoke test: $image (entry=$bin_path, min=${min_bytes}B, timeout=${timeout_secs}s)"

  # 1. Verify the binary exists and is not absurdly small.
  local size
  size="$(docker run --rm --entrypoint /usr/bin/stat "$image" -c '%s' "$bin_path" 2>/dev/null || true)"
  if [[ -z "$size" ]] || ! [[ "$size" =~ ^[0-9]+$ ]]; then
    echo "  smoke test FAIL: cannot stat $bin_path inside $image" >&2
    return 1
  fi
  if (( size < min_bytes )); then
    echo "  smoke test FAIL: $bin_path is ${size}B (< ${min_bytes}B). \
Almost certainly a corrupted/over-stripped binary." >&2
    return 1
  fi

  # 2. Verify the binary actually runs and produces SOME output. We don't
  # care about exit code (it'll usually fail without env vars), only that
  # it isn't completely silent — silent + exit 0 is the corruption signature.
  # Need /bin/sh inside the image for `timeout`; all our runtime images have it.
  local out
  out="$(docker run --rm \
           --entrypoint /bin/sh "$image" \
           -c "timeout ${timeout_secs}s ${bin_path} 2>&1 || true" \
           < /dev/null || true)"
  if [[ -z "${out//[[:space:]]/}" ]]; then
    echo "  smoke test FAIL: $bin_path produced zero output within ${timeout_secs}s. \
This is the silent-corruption signature (often a double-strip in the Dockerfile)." >&2
    return 1
  fi
  echo "  Smoke test passed (size=${size}B, first-line: $(printf '%s' "$out" | head -n1 | head -c 120))"
  return 0
}

smoke_test_for_service() {
  local service="$1"
  local versioned="$2"
  case "$service" in
    frontend) smoke_test_image "$versioned" "/usr/local/bin/backend" ;;
    backend)  smoke_test_image "$versioned" "/app/epochalquant" ;;
    agent)    smoke_test_image "$versioned" "/usr/local/bin/epochalquant-agent" ;;
    telegram) smoke_test_image "$versioned" "/app/epochalquant-telegram-bot" ;;
    discord)  smoke_test_image "$versioned" "/app/epochalquant-discord-bot" ;;
    arbitrage) smoke_test_image "$versioned" "/usr/local/bin/epochalquant_arbitrage" ;;
    *)        echo "  (no smoke test defined for $service)" ;;
  esac
}

# Runs the actual `docker [buildx] build` step. Caller controls whether
# cache is allowed via $1 ("cache" | "no-cache"). Kept as its own function
# so the auto-recovery path can rerun the same build with cache disabled
# without duplicating the build flag wiring.
do_build_image() {
  local cache_mode="$1"   # "cache" | "no-cache"
  local versioned="$2"
  local stable="$3"
  local context_dir="$4"

  local extra_args=()
  [[ "$cache_mode" == "no-cache" ]] && extra_args+=(--no-cache)

  if [[ "$USE_BUILDX" == "1" ]] || \
     ([[ "$USE_BUILDX" == "auto" ]] && docker buildx version >/dev/null 2>&1); then

    local cache_from_args=()
    if [[ "$cache_mode" != "no-cache" ]]; then
      cache_from_args+=(--cache-from "type=registry,ref=${stable}")
      cache_from_args+=(--cache-from "type=registry,ref=${versioned}")
    fi

    docker buildx build \
      --load \
      --pull \
      "${cache_from_args[@]}" \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      --build-arg "CARGO_INCREMENTAL=$CARGO_INCREMENTAL" \
      "${extra_args[@]}" \
      -t "$versioned" \
      "$context_dir"
  else
    docker build \
      --pull \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      --build-arg "CARGO_INCREMENTAL=$CARGO_INCREMENTAL" \
      "${extra_args[@]}" \
      -t "$versioned" \
      "$context_dir"
  fi
}

build_and_push() {
  local service="$1"
  local image="$2"
  local context_dir="$3"

  local base_image="${image%:*}"
  local versioned="${base_image}:${IMAGE_TAG}"
  local stable="${base_image}:${STABLE_TAG}"
  local latest="${base_image}:latest"

  [[ -d "$context_dir" ]] || die "missing context: $context_dir"

  echo "----"
  echo "Service : $service"
  echo "Tag     : $versioned"

  # Pull cache + stable for rollback safety
  docker pull "$stable" >/dev/null 2>&1 || true
  docker pull "$versioned" >/dev/null 2>&1 || true

  # Save rollback BEFORE overwrite
  if docker image inspect "$stable" >/dev/null 2>&1; then
    docker tag "$stable" "${base_image}:${ROLLBACK_TAG}"
    docker push "${base_image}:${ROLLBACK_TAG}"
  fi

  local initial_cache_mode="cache"
  [[ "$NO_CACHE" == "1" ]] && initial_cache_mode="no-cache"

  do_build_image "$initial_cache_mode" "$versioned" "$stable" "$context_dir"

  # ✅ Keep your frontend safety checks intact
  if [[ "$service" == "frontend" && "$VERIFY_FRONTEND" == "1" ]]; then
    docker run --rm --entrypoint /bin/sh "$versioned" -lc \
      "grep -R 'Confirm password' /web-dist/en-us/register/index.html >/dev/null" \
      || die "frontend validation failed"

    docker run --rm --entrypoint /bin/sh "$versioned" -lc \
      "! grep -R 'Register &#38; Credit Affiliate' /web-dist/en-us/register/index.html >/dev/null" \
      || die "old UI detected"

    # JS/WASM bindgen alignment: the JS shims and the .wasm must be produced
    # by the same wasm-bindgen version, or the browser will throw
    # `wasm.__wasm_bindgen_func_elem_NNN is not a function` on hydration and
    # the entire app fails to start. Cross-check the highest funcref index
    # referenced in the JS actually exists in the WASM module.
    docker run --rm --entrypoint /bin/sh "$versioned" -lc '
      js=/web-dist/epochalquant_frontend.js
      wasm=/web-dist/epochalquant_frontend_bg.wasm
      [ -f "$js" ] && [ -f "$wasm" ] || { echo "missing js or wasm in /web-dist" >&2; exit 1; }
      js_max=$(grep -oE "__wasm_bindgen_func_elem_[0-9]+" "$js" | sort -u | tail -1)
      [ -z "$js_max" ] && exit 0
      grep -aq "$js_max" "$wasm" || {
        echo "JS references $js_max but WASM does not export it" >&2; exit 1; }
    ' || die "frontend JS/WASM bindgen mismatch — wasm-pack and wasm-bindgen crate versions diverged in this build"
  fi

  # Per-service binary smoke test — refuses to publish a silently
  # corrupted image. If the first attempt fails AND we built with cache,
  # auto-recover once: prune cache mounts, drop the local image, rebuild
  # with --no-cache, and retest. This catches the "Dockerfile fix is in
  # but cached layers still serve the broken artifact" case automatically.
  if ! smoke_test_for_service "$service" "$versioned"; then
    if [[ "$initial_cache_mode" == "no-cache" ]]; then
      die "smoke test failed even with --no-cache; not retrying. Investigate the Dockerfile / source."
    fi
    echo "  ⚠️  Smoke test failed on cached build. Pruning BuildKit cache mounts and rebuilding clean..." >&2
    if docker buildx version >/dev/null 2>&1; then
      docker buildx prune --force --filter "type=exec.cachemount" 2>/dev/null \
        || docker buildx prune --force 2>/dev/null \
        || true
    fi
    docker image rm -f "$versioned" >/dev/null 2>&1 || true
    do_build_image "no-cache" "$versioned" "$stable" "$context_dir"
    smoke_test_for_service "$service" "$versioned" \
      || die "smoke test failed after no-cache rebuild; the Dockerfile or source is producing a broken binary. Refusing to publish $versioned."
  fi

  docker push "$versioned"

  # 🔥 Zero-downtime pointer switch
  docker tag "$versioned" "$stable"
  docker push "$stable"

  if [[ "$PUSH_LATEST" == "1" ]]; then
    docker tag "$versioned" "$latest"
    docker push "$latest"
  fi
}

IFS=',' read -r -a selected_services <<< "$SERVICES"

dispatch_service() {
  local service="$1"
  case "$service" in
    frontend) build_and_push "frontend" "$frontend_image" "$ROOT_DIR/EpochalQuant_Frontend" ;;
    backend)  build_and_push "backend"  "$backend_image"  "$ROOT_DIR/EpochalQuant_Bot" ;;
    agent)    build_and_push "agent"    "$agent_image"    "$ROOT_DIR/EpochalQuant_Agent" ;;
    telegram) build_and_push "telegram" "$telegram_image" "$ROOT_DIR/EpochalQuant_Telegram" ;;
    discord)  build_and_push "discord"  "$discord_image"  "$ROOT_DIR/EpochalQuant_Discord" ;;
    arbitrage) build_and_push "arbitrage" "$arbitrage_image" "$ROOT_DIR/EpochalQuant_Arbitrage" ;;
    *)        die "unknown service '$service'" ;;
  esac
}

if [[ "${PARALLEL_BUILDS:-0}" =~ ^[1-9][0-9]*$ ]]; then
  log_dir="$(mktemp -d -t epochalquant-publish-XXXXXX)"
  trap 'rm -rf "$log_dir"' EXIT
  echo "Parallel builds enabled: PARALLEL_BUILDS=$PARALLEL_BUILDS  logs=$log_dir"

  running_pids=()
  running_names=()
  failed_services=()

  reap_finished() {
    local -a still_pids=()
    local -a still_names=()
    local i
    for i in "${!running_pids[@]}"; do
      local pid="${running_pids[$i]}"
      local name="${running_names[$i]}"
      if kill -0 "$pid" 2>/dev/null; then
        still_pids+=("$pid")
        still_names+=("$name")
      else
        if wait "$pid"; then
          echo "--- [$name] OK ---"
        else
          echo "--- [$name] FAILED ---" >&2
          failed_services+=("$name")
        fi
        sed "s|^|[$name] |" "$log_dir/$name.log" || true
      fi
    done
    running_pids=("${still_pids[@]+${still_pids[@]}}")
    running_names=("${still_names[@]+${still_names[@]}}")
  }

  for service in "${selected_services[@]}"; do
    while (( ${#running_pids[@]} >= PARALLEL_BUILDS )); do
      sleep 1
      reap_finished
    done
    ( dispatch_service "$service" ) >"$log_dir/$service.log" 2>&1 &
    running_pids+=($!)
    running_names+=("$service")
    echo "[$service] started (pid $!)"
  done

  while (( ${#running_pids[@]} > 0 )); do
    sleep 1
    reap_finished
  done

  if (( ${#failed_services[@]} > 0 )); then
    die "builds failed: ${failed_services[*]}"
  fi
else
  for service in "${selected_services[@]}"; do
    dispatch_service "$service"
  done
fi

echo
echo "✅ Deploy complete"
echo "Version : $IMAGE_TAG"
echo "Stable  : $STABLE_TAG (zero-downtime pointer)"
echo "Rollback: $ROLLBACK_TAG"
