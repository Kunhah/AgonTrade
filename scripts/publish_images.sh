#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG=${IMAGE_TAG:-}
ROLLBACK_TAG=${ROLLBACK_TAG:-previous}
STABLE_TAG=${STABLE_TAG:-stable}

# frontend-axiom is the same EpochalQuant_Frontend source rebranded as Axiom
# Finance (SITE_BRAND=axiom). It is in the default set on purpose: the two sites
# must ship together, so a frontend change never reaches only one of them.
SERVICES=${SERVICES:-frontend,frontend-axiom,backend,agent,telegram,discord,arbitrage}

NO_CACHE=${NO_CACHE:-0}
VERIFY_FRONTEND=${VERIFY_FRONTEND:-1}
USE_BUILDX=${USE_BUILDX:-auto}
PUSH_LATEST=${PUSH_LATEST:-1}
# How many times to retry a registry push before giving up on it.
PUSH_RETRIES=${PUSH_RETRIES:-3}
# `:latest` aliases that could not be pushed. Non-fatal, but reported at the end
# so a flake is never silent. A file rather than an array because PARALLEL_BUILDS
# runs each service in a `( ... ) &` subshell, and a subshell's array assignments
# never reach the parent that prints the summary.
FAILED_LATEST_LOG="$(mktemp -t epochalquant-latest-push-XXXXXX)"
# "<image base>\t<versioned ref>" for every service whose versioned and stable
# tags both reached the registry. A file for the same subshell reason as above.
# Read on exit to print the exact docker-compose edits for this release.
PUBLISHED_LOG="$(mktemp -t epochalquant-published-XXXXXX)"
log_dir=""
trap on_exit EXIT
MIN_FREE_MB=${MIN_FREE_MB:-4096}
# The compose file Dokploy deploys. It pins literal image tags, so a publish
# changes nothing there until those tags are edited; the exit summary says how.
DOKPLOY_COMPOSE_FILE=${DOKPLOY_COMPOSE_FILE:-}
# 1 = rewrite those pinned tags in place on exit (default). 0 = only print the
# edit. Either way nothing is committed or pushed; that stays a deliberate step.
UPDATE_COMPOSE=${UPDATE_COMPOSE:-1}
CARGO_INCREMENTAL=${CARGO_INCREMENTAL:-0}
# Frontend wasm build shape. Only affects the `frontend` image build.
#   0 = wasm-pack monolith. The proven path, and the ONLY one ever validated in a browser.
#   1 = `dx build --wasm-split`. EXPERIMENTAL.
#
# THIS DEFAULT MUST STAY 0.
#
# It was briefly flipped to 1 on 2026-07-23 and took production down: the Dockerfile passed the
# cargo *feature* `wasm-split` but never dx's *CLI flag* `--wasm-split`, so the splitter never
# ran. The wasm was compiled with `./__wasm_split.js` imports that were never generated, and
# dx's `snippets/` (which it writes to $DXOUT/wasm/, not $DXOUT/assets/) was never copied into
# the image. Four static ESM imports 404'd, module evaluation aborted, the wasm never
# instantiated -- SSR shell painted, chart dead, every button inert. No perf was gained either:
# the shipped bundle was an unsplit monolith that was also broken.
#
# The asset-graph gate (verify_frontend_asset_graph below) now catches that entire class before
# a push, and it runs unconditionally in BOTH modes. Do not add a mode-conditional bypass around
# any correctness check -- see the comment on that function for why.
WASM_SPLIT=${WASM_SPLIT:-0}
# Opt-in: run up to N builds concurrently (0 = serial, preserves legacy behavior).
# Builds are independent (separate buildkit cache ids per Dockerfile), so parallel
# runs avoid lock contention. Logs are captured per-service and replayed on completion.
PARALLEL_BUILDS=${PARALLEL_BUILDS:-0}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/scripts/lib/docker_bootstrap.sh"
source "$ROOT_DIR/scripts/lib/asset_graph.sh"

root_sha="$(git -C "$ROOT_DIR" rev-parse --short=8 HEAD 2>/dev/null || echo "nogit")"
timestamp_utc="$(date -u +%Y%m%d-%H%M%S)"

if [[ -z "$IMAGE_TAG" ]]; then
  IMAGE_TAG="${timestamp_utc}-${root_sha}"
fi

frontend_image=${EPOCHALQUANT_FRONTEND_IMAGE:-docker.io/kunhah/epochalquant-frontend:latest}
axiom_frontend_image=${AXIOM_FRONTEND_IMAGE:-docker.io/kunhah/axiomfinance-frontend:latest}
# Public origin the Axiom build bakes into canonical/OG/hreflang URLs.
AXIOM_SITE_URL=${AXIOM_SITE_URL:-https://axiomfinance.duckdns.org}
backend_image=${EPOCHALQUANT_BACKEND_IMAGE:-docker.io/kunhah/epochalquant-backend:latest}
agent_image=${EPOCHALQUANT_AGENT_IMAGE:-docker.io/kunhah/epochalquant-agent:latest}
telegram_image=${EPOCHALQUANT_TELEGRAM_IMAGE:-docker.io/kunhah/epochalquant-telegram:latest}
discord_image=${EPOCHALQUANT_DISCORD_IMAGE:-docker.io/kunhah/epochalquant-discord:latest}
arbitrage_image=${EPOCHALQUANT_ARBITRAGE_IMAGE:-docker.io/kunhah/epochalquant-arbitrage:latest}

DOKPLOY_COMPOSE_FILE=${DOKPLOY_COMPOSE_FILE:-$ROOT_DIR/docker-compose.dokploy.yml}

die() {
  echo "ERROR: $*" >&2
  exit 1
}

# Prints, for every image published in this run, each active `image:` line in
# the Dokploy compose file that references it, what it says now and what it
# should say, then applies that edit (UPDATE_COMPOSE=1) or prints the sed
# command that would. Runs on failure too: a run that dies on service 4 has
# still shipped services 1-3, and those pins are worth updating (the others keep
# their current tags, so the file never points at an image that is not pushed).
print_compose_updates() {
  [[ -s "$PUBLISHED_LOG" ]] || return 0
  local compose="$DOKPLOY_COMPOSE_FILE"
  local rel="${compose#"$ROOT_DIR"/}"
  echo
  echo "📝 Dokploy compose: $rel"
  if [[ ! -f "$compose" ]]; then
    echo "   (file not found; set DOKPLOY_COMPOSE_FILE to point at it)"
    return 0
  fi

  local sed_exprs=()
  local base new line_no old_ref line_text
  while IFS=$'\t' read -r base new; do
    local matches
    # Active (uncommented) `image:` lines only; pull out the "<base>:<tag>" ref.
    matches="$(awk -v base="${base}:" '
      /^[[:space:]]*image:/ {
        i = index($0, base)
        if (i) { ref = substr($0, i); sub(/[}[:space:]].*$/, "", ref); print NR "\t" ref "\t" $0 }
      }' "$compose")"
    echo
    echo "   ${base##*/}  ->  ${new##*:}"
    if [[ -z "$matches" ]]; then
      echo "     not used by any active service in $rel; nothing to change"
      continue
    fi
    local needs_change=0
    while IFS=$'\t' read -r line_no old_ref line_text; do
      if [[ "$old_ref" == "$new" ]]; then
        echo "     line $line_no: already $new"
        continue
      fi
      needs_change=1
      echo "     line $line_no: ${old_ref##*:}  ->  ${new##*:}"
      if [[ "$line_text" == *'${'* ]]; then
        echo "       (this line reads an env var first; clear it in Dokploy or it overrides the tag)"
      fi
    done <<<"$matches"
    (( needs_change )) && sed_exprs+=("/^[[:space:]]*image:/s#${base}:[^}[:space:]]*#${new}#")
  done <"$PUBLISHED_LOG"

  if (( ${#sed_exprs[@]} == 0 )); then
    echo
    echo "   $rel already points at everything published. Nothing to change."
    return 0
  fi
  local expr sed_args=() cmd="sed -i"
  for expr in "${sed_exprs[@]}"; do
    sed_args+=(-e "$expr")
    cmd+=" -e '$expr'"
  done
  echo
  if [[ "$UPDATE_COMPOSE" == "1" ]]; then
    if sed -i "${sed_args[@]}" "$compose"; then
      echo "   ✅ Updated $rel. Review, commit, push, then redeploy the compose app in Dokploy:"
      echo "     git -C $(printf '%q' "$ROOT_DIR") diff -- $(printf '%q' "$rel")"
      return 0
    fi
    echo "   ⚠️  Could not rewrite $rel automatically; apply it by hand:" >&2
  else
    echo "   Apply all of the above with (UPDATE_COMPOSE=0, so the file was left as is):"
  fi
  echo "     $cmd $rel"
  echo "   Then commit, push, and redeploy the compose app in Dokploy."
}

on_exit() {
  local status=$?
  # Only the top-level shell reports and cleans up; a PARALLEL_BUILDS subshell
  # exiting must not print a partial summary or delete the shared logs.
  [[ "$BASHPID" == "$$" ]] || return "$status"
  print_compose_updates || true
  rm -f "$FAILED_LATEST_LOG" "$PUBLISHED_LOG"
  [[ -n "$log_dir" ]] && rm -rf "$log_dir"
  return "$status"
}

# Registry pushes fail for two very different reasons, and `set -e` used to treat
# them the same. A rejected push is a real problem. A `net/http: timeout awaiting
# response headers` from Docker Hub, on a push whose every layer already reported
# "Layer already exists", is weather -- and because the services publish in
# sequence, one such flake aborted the whole run, sometimes after the important
# tags had already landed. Retry with a short backoff before deciding it is real.
push_with_retry() {
  local ref="$1"
  local attempts="${PUSH_RETRIES:-3}"
  local delay=5
  local n=1
  while true; do
    if docker push "$ref"; then
      return 0
    fi
    if (( n >= attempts )); then
      echo "WARN: push of $ref failed after $attempts attempts" >&2
      return 1
    fi
    echo "  push of $ref failed (attempt $n/$attempts); retrying in ${delay}s ..." >&2
    sleep "$delay"
    delay=$(( delay * 2 ))
    n=$(( n + 1 ))
  done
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
    frontend|frontend-axiom) smoke_test_image "$versioned" "/usr/local/bin/backend" ;;
    # The backend image also ships the four research collectors as separate
    # compose services. They are what a strategy test's dataset depends on, and
    # a missing/corrupt collector binary otherwise surfaces only as a container
    # that restarts quietly while the volume stops advancing — so verify each.
    backend)
      smoke_test_image "$versioned" "/app/epochalquant" || return 1
      smoke_test_image "$versioned" "/app/live_collector" || return 1
      smoke_test_image "$versioned" "/app/l2_collector" || return 1
      smoke_test_image "$versioned" "/app/options_surface_collector" || return 1
      smoke_test_image "$versioned" "/app/bybit_l2_collector" || return 1
      ;;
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
  local service="$5"

  local extra_args=()
  [[ "$cache_mode" == "no-cache" ]] && extra_args+=(--no-cache)
  # Per-route WASM code-splitting is a frontend-only build arg; only pass it there so the
  # other services' Dockerfiles don't warn about an unconsumed build-arg.
  [[ "$service" == frontend* ]] && extra_args+=(--build-arg "WASM_SPLIT=$WASM_SPLIT")
  # The frontend backend embeds the root-level marketing articles with include_str!.
  # Keep them outside its primary context while explicitly making them available to
  # BuildKit as a named context.
  [[ "$service" == frontend* ]] && extra_args+=(--build-context "marketing=$ROOT_DIR/marketing")
  [[ "$service" == "frontend-axiom" ]] && extra_args+=(
    --build-arg "SITE_BRAND=axiom"
    --build-arg "EPOCHALQUANT_SITE_URL=$AXIOM_SITE_URL"
  )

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

  # Save rollback BEFORE overwrite. Retried like every other push: a bare
  # `docker push` here let a single Docker Hub timeout abort the whole run
  # before this service was even built. Still fatal after retries, because
  # moving $stable without a saved rollback would lose the previous release.
  if docker image inspect "$stable" >/dev/null 2>&1; then
    docker tag "$stable" "${base_image}:${ROLLBACK_TAG}"
    push_with_retry "${base_image}:${ROLLBACK_TAG}" \
      || die "could not push rollback tag ${base_image}:${ROLLBACK_TAG}; refusing to move $stable without it"
  fi

  local initial_cache_mode="cache"
  [[ "$NO_CACHE" == "1" ]] && initial_cache_mode="no-cache"

  do_build_image "$initial_cache_mode" "$versioned" "$stable" "$context_dir" "$service"

  # Asset-graph gate. Walks the shipped bundle's real reference graph (HTML -> script/link
  # -> JS -> ESM imports -> ...), resolves every specifier the way a browser would, and
  # refuses to publish if anything it references is not servable.
  #
  # This call carries NO conditional -- not VERIFY_FRONTEND, not WASM_SPLIT, not NO_CACHE.
  # That is deliberate and is the whole lesson of the 2026-07-23 outage: the JS/WASM check
  # that would have caught it was wrapped in `if [[ "$WASM_SPLIT" != "1" ]]`, i.e. gated on
  # the very variable that selected the risky path, so it was disabled exactly when needed.
  # A build mode must never choose which correctness checks apply. WASM_SPLIT is passed only
  # as an *expectation* to assert against, never as a reason to skip.
  if [[ "$service" == frontend* ]]; then
    local expect_mode="wasmpack"
    [[ "$WASM_SPLIT" == "1" ]] && expect_mode="dx"
    verify_frontend_asset_graph "$versioned" "$expect_mode" \
      || die "frontend asset-graph verification failed; refusing to publish $versioned"
  fi

  # ✅ Keep your frontend safety checks intact
  if [[ "$service" == frontend* && "$VERIFY_FRONTEND" == "1" ]]; then
    docker run --rm --entrypoint /bin/sh "$versioned" -lc \
      "grep -R 'Confirm password' /web-dist/en-us/register/index.html >/dev/null" \
      || die "frontend validation failed"

    docker run --rm --entrypoint /bin/sh "$versioned" -lc \
      "! grep -R 'Register &#38; Credit Affiliate' /web-dist/en-us/register/index.html >/dev/null" \
      || die "old UI detected"

    # The rebrand is a text rewrite at build time; prove it actually happened
    # before this image can be served as a different company's site.
    if [[ "$service" == "frontend-axiom" ]]; then
      docker run --rm --entrypoint /bin/sh "$versioned" -lc \
        "grep -q 'Axiom Finance' /web-dist/en-us/index.html && ! grep -qw 'EpochalQuant' /web-dist/en-us/index.html" \
        || die "Axiom build still shows the EpochalQuant name; refusing to publish $versioned"
    fi

    # Build-shape assertion: the image must actually be the shape we asked for.
    #
    # The 2026-07-23 outage shipped an image whose /web-dist/assets/ tripped the SSG's
    # filename-glob "is this a split build?" heuristic, which emitted
    # `<meta name="eq-boot-mode" content="dx">`, which told bootstrap.js to skip its own
    # glue import -- removing the only fallback launcher. Assert the monolith shape
    # explicitly so a stale or half-copied assets/ dir can never do that again.
    if [[ "$WASM_SPLIT" == "0" ]]; then
      docker run --rm --entrypoint /bin/sh "$versioned" -lc '
        set -e
        [ -f /web-dist/epochalquant_frontend.js ] \
          || { echo "monolith glue /web-dist/epochalquant_frontend.js is missing" >&2; exit 1; }
        [ -f /web-dist/epochalquant_frontend_bg.wasm ] \
          || { echo "monolith wasm /web-dist/epochalquant_frontend_bg.wasm is missing" >&2; exit 1; }
        ls /web-dist/snippets/*/inline0.js >/dev/null 2>&1 \
          || { echo "wasm-bindgen snippets/ missing from image (the 07-23 failure mode)" >&2; exit 1; }
        if ls /web-dist/assets/epochalquant_frontend-*.js >/dev/null 2>&1; then
          echo "dx split assets present in a monolith build -- stale web-dist/assets/ will flip the SSG boot mode" >&2; exit 1
        fi
        if grep -q "eq-boot-mode" /web-dist/en-us/index.html; then
          echo "eq-boot-mode meta emitted in a monolith build -- bootstrap.js would skip its glue import" >&2; exit 1
        fi
      ' || die "frontend build-shape mismatch (expected wasm-pack monolith, WASM_SPLIT=0)"
    fi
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
    do_build_image "no-cache" "$versioned" "$stable" "$context_dir" "$service"
    smoke_test_for_service "$service" "$versioned" \
      || die "smoke test failed after no-cache rebuild; the Dockerfile or source is producing a broken binary. Refusing to publish $versioned."
    # The rebuild produced a different image, so re-verify its asset graph. Skipping this
    # would let the retry path publish exactly the kind of bundle the gate exists to stop.
    if [[ "$service" == frontend* ]]; then
      local retry_expect_mode="wasmpack"
      [[ "$WASM_SPLIT" == "1" ]] && retry_expect_mode="dx"
      verify_frontend_asset_graph "$versioned" "$retry_expect_mode" \
        || die "frontend asset-graph verification failed after no-cache rebuild; refusing to publish $versioned"
    fi
  fi

  # The two authoritative references. A failure here is fatal: nothing downstream
  # can deploy an image that is not in the registry.
  push_with_retry "$versioned" \
    || die "could not push $versioned to the registry; nothing was published for $service"

  # 🔥 Zero-downtime pointer switch
  docker tag "$versioned" "$stable"
  push_with_retry "$stable" \
    || die "pushed $versioned but could not move $stable onto it; the deploy pointer is stale, re-run to retry"
  printf '%s\t%s\n' "$base_image" "$versioned" >>"$PUBLISHED_LOG"

  # `:latest` is a convenience alias, and by this point the versioned tag and
  # $stable are both already in the registry -- the release has effectively
  # shipped. Losing the alias to a registry hiccup is not a reason to abandon the
  # services still queued behind this one, so this one warns instead of aborting.
  # The summary at the end reports it, and `docker push <image>:latest` fixes it.
  if [[ "$PUSH_LATEST" == "1" ]]; then
    docker tag "$versioned" "$latest"
    if ! push_with_retry "$latest"; then
      echo "$latest" >>"$FAILED_LATEST_LOG"
    fi
  fi
}

IFS=',' read -r -a selected_services <<< "$SERVICES"

dispatch_service() {
  local service="$1"
  case "$service" in
    frontend) build_and_push "frontend" "$frontend_image" "$ROOT_DIR/EpochalQuant_Frontend" ;;
    frontend-axiom) build_and_push "frontend-axiom" "$axiom_frontend_image" "$ROOT_DIR/EpochalQuant_Frontend" ;;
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

# The versioned and stable tags are in the registry by now -- those are fatal on
# failure. Only the convenience alias can reach this point broken, so say so
# plainly rather than letting a green "Deploy complete" imply otherwise.
if [[ -s "$FAILED_LATEST_LOG" ]]; then
  echo
  echo "⚠️  The ':latest' alias did not publish for:"
  sed 's/^/     /' "$FAILED_LATEST_LOG"
  echo "   The release itself shipped -- $IMAGE_TAG and $STABLE_TAG are both live."
  echo "   To fix the alias, re-run just the push:"
  sed 's|^|     docker push |' "$FAILED_LATEST_LOG"
fi
