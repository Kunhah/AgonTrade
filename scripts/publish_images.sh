#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG=${IMAGE_TAG:-}
ROLLBACK_TAG=${ROLLBACK_TAG:-previous}
STABLE_TAG=${STABLE_TAG:-stable}

# frontend-agon is the AgonTrade_Frontend source branded as AgonTrade, the
# brand being launched (2026-10) and the only site in the default set.
# `frontend` (the AgonTrade brand) is parked: add it to SERVICES explicitly
# and deploy with COMPOSE_PROFILES=agontrade to bring that site back.
# discord is not in the default set: its service is commented out in the
# Dokploy compose, so building it only cost ~2 minutes for an unused image.
SERVICES=${SERVICES:-frontend-agon,backend,agent,telegram,arbitrage}
# Release codegen units for the Rust services other than the frontend (whose
# wasm size depends on 1). Unset = the Dockerfiles' default of 16; set 1 for
# the fully serial, max-optimization build at roughly 2-3x the compile time.
CODEGEN_UNITS=${CODEGEN_UNITS:-}
# Skip a service whose source is unchanged since an image was last published
# from it (see source_fingerprint). 1 = always rebuild every selected service.
FORCE_REBUILD=${FORCE_REBUILD:-0}
# 1 = `--pull`: re-resolve floating base tags (rust:1.88-slim, ...) on Docker
# Hub every build. Off by default: each republish of a base tag invalidates
# every layer above it, so a code-only release silently became a from-scratch
# rebuild of apt, rustup and every crate. Turn on deliberately to pick up base
# image security updates.
PULL_BASE=${PULL_BASE:-0}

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
FAILED_LATEST_LOG="$(mktemp -t agontrade-latest-push-XXXXXX)"
# "<image base>\t<versioned ref>" for every service whose versioned and stable
# tags both reached the registry. A file for the same subshell reason as above.
# Read on exit to print the exact docker-compose edits for this release.
PUBLISHED_LOG="$(mktemp -t agontrade-published-XXXXXX)"
log_dir=""
trap on_exit EXIT
MIN_FREE_MB=${MIN_FREE_MB:-4096}
# The compose file Dokploy deploys. It pins literal image tags, so a publish
# changes nothing there until those tags are edited; the exit summary says how.
DOKPLOY_COMPOSE_FILE=${DOKPLOY_COMPOSE_FILE:-}
# 1 = rewrite those pinned tags in place on exit (default). 0 = only print the
# edit. Either way nothing is committed or pushed; that stays a deliberate step.
UPDATE_COMPOSE=${UPDATE_COMPOSE:-1}
# Dokploy API credentials for uploading that file and redeploying (sync_dokploy).
# Kept outside the repo so the API key can never be committed.
DOKPLOY_ENV_FILE=${DOKPLOY_ENV_FILE:-$HOME/.config/agontrade/dokploy.env}
# ask = prompt on a terminal (default), 1 = always redeploy, 0 = upload only.
DOKPLOY_DEPLOY=${DOKPLOY_DEPLOY:-ask}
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

frontend_image=${agontrade_FRONTEND_IMAGE:-docker.io/kunhah/agontrade-frontend:latest}
agon_frontend_image=${AGON_FRONTEND_IMAGE:-docker.io/kunhah/agontrade-frontend:latest}
# Public origins each brand bakes into canonical/OG/hreflang URLs.
AGON_SITE_URL=${AGON_SITE_URL:-https://agontrade.io}
agontrade_SITE_URL=${agontrade_SITE_URL:-https://agontrade.cloud}
backend_image=${agontrade_BACKEND_IMAGE:-docker.io/kunhah/agontrade-backend:latest}
agent_image=${agontrade_AGENT_IMAGE:-docker.io/kunhah/agontrade-agent:latest}
telegram_image=${agontrade_TELEGRAM_IMAGE:-docker.io/kunhah/agontrade-telegram:latest}
discord_image=${agontrade_DISCORD_IMAGE:-docker.io/kunhah/agontrade-discord:latest}
arbitrage_image=${agontrade_ARBITRAGE_IMAGE:-docker.io/kunhah/agontrade-arbitrage:latest}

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

# Pushes the updated compose file to Dokploy through its API, which replaces
# pasting it into the UI by hand, then optionally redeploys. Does nothing unless
# DOKPLOY_URL, DOKPLOY_API_KEY and DOKPLOY_COMPOSE_ID are set (in the
# environment or in DOKPLOY_ENV_FILE). Before it overwrites anything, it checks
# that the file Dokploy has now matches the local one apart from image tags. If
# someone edited the compose in the UI, it prints the diff and stops instead of
# discarding that edit. DOKPLOY_FORCE=1 overwrites anyway.
sync_dokploy() {
  [[ -s "$PUBLISHED_LOG" && "$UPDATE_COMPOSE" == "1" && -f "$DOKPLOY_COMPOSE_FILE" ]] || return 0
  if [[ -f "$DOKPLOY_ENV_FILE" ]]; then
    # shellcheck disable=SC1090
    set -a; source "$DOKPLOY_ENV_FILE"; set +a
  fi
  if [[ -z "${DOKPLOY_URL:-}" || -z "${DOKPLOY_API_KEY:-}" || -z "${DOKPLOY_COMPOSE_ID:-}" ]]; then
    echo
    echo "   💡 To skip pasting it into Dokploy, put DOKPLOY_URL, DOKPLOY_API_KEY and"
    echo "      DOKPLOY_COMPOSE_ID in $DOKPLOY_ENV_FILE (see scripts/dokploy.env.example)."
    return 0
  fi
  local api="${DOKPLOY_URL%/}/api"
  local remote_json remote_file
  echo
  echo "☁️  Dokploy: syncing compose $DOKPLOY_COMPOSE_ID"
  if ! remote_json="$(curl -fsS -H "x-api-key: $DOKPLOY_API_KEY" \
      "$api/compose.one?composeId=$DOKPLOY_COMPOSE_ID")"; then
    echo "   ⚠️  Could not read the compose from Dokploy; nothing uploaded." >&2
    return 1
  fi
  remote_file="$(jq -r '.composeFile // empty' <<<"$remote_json")"

  # Same text apart from the tags on our own images = safe to overwrite.
  local strip='s#(docker\.io/kunhah/agontrade-[a-z-]+):[A-Za-z0-9._-]+#\1:TAG#g'
  local drift
  drift="$(diff <(sed -E "$strip" <<<"$remote_file") <(sed -E "$strip" "$DOKPLOY_COMPOSE_FILE") || true)"
  if [[ -n "$drift" && "${DOKPLOY_FORCE:-0}" != "1" ]]; then
    echo "   ⚠️  The compose in Dokploy differs from the local file in more than image tags" >&2
    echo "      (< Dokploy, > local). Not uploading, so nothing is overwritten:" >&2
    sed 's/^/      /' <<<"$drift" | head -40 >&2
    echo "      Copy those edits into the repo and re-run, or set DOKPLOY_FORCE=1 to overwrite them." >&2
    return 1
  fi

  if ! jq -n --arg id "$DOKPLOY_COMPOSE_ID" --rawfile f "$DOKPLOY_COMPOSE_FILE" \
      '{composeId: $id, composeFile: $f}' |
    curl -fsS -o /dev/null -X POST -H "x-api-key: $DOKPLOY_API_KEY" \
      -H 'Content-Type: application/json' --data-binary @- "$api/compose.update"; then
    echo "   ⚠️  Upload to Dokploy failed; paste the file by hand." >&2
    return 1
  fi
  echo "   ✅ Compose uploaded to Dokploy."

  local deploy="${DOKPLOY_DEPLOY:-ask}"
  if [[ "$deploy" == "ask" ]]; then
    deploy=0
    if [[ -t 0 ]]; then
      local reply
      read -r -p "   Redeploy the compose app now? [y/N] " reply || true
      [[ "$reply" =~ ^[Yy] ]] && deploy=1
    fi
  fi
  if [[ "$deploy" == "1" ]]; then
    if curl -fsS -o /dev/null -X POST -H "x-api-key: $DOKPLOY_API_KEY" \
        -H 'Content-Type: application/json' \
        --data "$(jq -n --arg id "$DOKPLOY_COMPOSE_ID" '{composeId: $id}')" \
        "$api/compose.deploy"; then
      echo "   🚀 Redeploy queued. Follow it in the Dokploy UI."
    else
      echo "   ⚠️  Redeploy request failed; click Deploy in Dokploy." >&2
      return 1
    fi
  else
    echo "   Not redeployed. Click Deploy in Dokploy (or set DOKPLOY_DEPLOY=1)."
  fi
}

on_exit() {
  local status=$?
  # Only the top-level shell reports and cleans up; a PARALLEL_BUILDS subshell
  # exiting must not print a partial summary or delete the shared logs.
  [[ "$BASHPID" == "$$" ]] || return "$status"
  print_compose_updates || true
  # Sync only after a fully successful run. A partial run still rewrites the
  # local file, which can be reviewed and uploaded by hand.
  [[ "$status" == "0" ]] && { sync_dokploy || true; }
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

# Generic form of push_with_retry, for registry-side operations (imagetools).
retry_cmd() {
  local attempts="${PUSH_RETRIES:-3}"
  local delay=5
  local n=1
  while true; do
    if "$@"; then
      return 0
    fi
    if (( n >= attempts )); then
      echo "WARN: '$*' failed after $attempts attempts" >&2
      return 1
    fi
    echo "  '$*' failed (attempt $n/$attempts); retrying in ${delay}s ..." >&2
    sleep "$delay"
    delay=$(( delay * 2 ))
    n=$(( n + 1 ))
  done
}

# Digest of the image a registry ref points at, or non-zero if it does not
# exist. `imagetools create` (buildx 0.36) wraps a single image in a one-entry
# index, so a retagged ref has a different top-level digest from the pushed
# image; unwrap that index so two refs compare equal iff they are one image.
remote_digest() {
  local raw
  raw="$(docker buildx imagetools inspect --raw "$1" 2>/dev/null)" || return 1
  [[ -n "$raw" ]] || return 1
  printf '%s' "$raw" | python3 -c '
import hashlib, json, sys
raw = sys.stdin.buffer.read()
doc = json.loads(raw)
entries = doc.get("manifests") or []
if len(entries) == 1:
    print(entries[0]["digest"].split(":", 1)[1])
else:
    print(hashlib.sha256(raw).hexdigest())
'
}

# Point one or more tags at an image that is already in the registry, without
# pulling or pushing a single layer. A single-source `imagetools create` copies
# the manifest as-is, so the digest is unchanged. This replaced pulling every
# service's :stable just to push it back as :previous, and re-pushing each image
# under :stable and :latest -- every one of those re-checked every layer against
# Docker Hub, which is both slow and where the timeouts kept landing.
retag_remote() {
  local src="$1"
  shift
  local args=()
  local dst
  for dst in "$@"; do args+=(-t "$dst"); done
  retry_cmd docker buildx imagetools create "${args[@]}" "$src" >/dev/null
}

# The ref the Dokploy compose currently pins for an image base, if any.
compose_pinned_ref() {
  local base="$1"
  [[ -f "$DOKPLOY_COMPOSE_FILE" ]] || return 0
  awk -v base="${base}:" '
    /^[[:space:]]*image:/ {
      i = index($0, base)
      if (i) { ref = substr($0, i); sub(/[}[:space:]].*$/, "", ref); print ref; exit }
    }' "$DOKPLOY_COMPOSE_FILE"
}

brand_for_service() {
  case "$1" in
    frontend) echo "agontrade" ;;
    frontend-agon) echo "agon" ;;
  esac
}

site_url_for_service() {
  case "$1" in
    frontend) echo "$agontrade_SITE_URL" ;;
    frontend-agon) echo "$AGON_SITE_URL" ;;
  esac
}

# Hash of everything a service's image is built from: the context repo's HEAD,
# its uncommitted diff, its untracked (non-ignored) files, the frontend's
# `marketing` named context, and the build args this script varies. Published
# as an extra `src-<hash>` tag, so the next run can see that an identical
# source has already been built, tested and pushed, and skip all of it. Prints
# nothing (no skip possible) when the context is not a git checkout.
source_fingerprint() {
  local service="$1"
  local ctx="$2"
  git -C "$ctx" rev-parse --verify -q HEAD >/dev/null 2>&1 || return 0
  {
    echo "service=$service wasm_split=$WASM_SPLIT incremental=$CARGO_INCREMENTAL cgu=$CODEGEN_UNITS"
    echo "brand=$(brand_for_service "$service") site=$(site_url_for_service "$service")"
    git -C "$ctx" rev-parse HEAD
    git -C "$ctx" diff HEAD --binary --no-ext-diff --no-textconv
    (cd "$ctx" && git ls-files -z --others --exclude-standard | xargs -0 -r sha256sum)
    if [[ "$service" == frontend* ]]; then
      git -C "$ROOT_DIR" rev-parse HEAD:marketing 2>/dev/null || true
      git -C "$ROOT_DIR" diff HEAD --binary --no-ext-diff --no-textconv -- marketing
      (cd "$ROOT_DIR" && git ls-files -z --others --exclude-standard -- marketing | xargs -0 -r sha256sum)
    fi
  } | sha256sum | cut -c1-16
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
    frontend|frontend-agon) smoke_test_image "$versioned" "/usr/local/bin/backend" ;;
    # The backend image also ships the four research collectors as separate
    # compose services. They are what a strategy test's dataset depends on, and
    # a missing/corrupt collector binary otherwise surfaces only as a container
    # that restarts quietly while the volume stops advancing — so verify each.
    backend)
      smoke_test_image "$versioned" "/app/agontrade" || return 1
      smoke_test_image "$versioned" "/app/live_collector" || return 1
      smoke_test_image "$versioned" "/app/l2_collector" || return 1
      smoke_test_image "$versioned" "/app/options_surface_collector" || return 1
      smoke_test_image "$versioned" "/app/bybit_l2_collector" || return 1
      ;;
    agent)    smoke_test_image "$versioned" "/usr/local/bin/agontrade-agent" ;;
    telegram) smoke_test_image "$versioned" "/app/agontrade-telegram-bot" ;;
    discord)  smoke_test_image "$versioned" "/app/agontrade-discord-bot" ;;
    arbitrage) smoke_test_image "$versioned" "/usr/local/bin/agontrade_arbitrage" ;;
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
  [[ "$service" == frontend* ]] && extra_args+=(
    --build-arg "SITE_BRAND=$(brand_for_service "$service")"
    --build-arg "agontrade_SITE_URL=$(site_url_for_service "$service")"
  )
  [[ "$PULL_BASE" == "1" ]] && extra_args+=(--pull)
  [[ -n "$CODEGEN_UNITS" && "$service" != frontend* ]] \
    && extra_args+=(--build-arg "CARGO_CODEGEN_UNITS=$CODEGEN_UNITS")

  if [[ "$USE_BUILDX" == "1" ]] || \
     ([[ "$USE_BUILDX" == "auto" ]] && docker buildx version >/dev/null 2>&1); then

    local cache_from_args=()
    if [[ "$cache_mode" != "no-cache" ]]; then
      cache_from_args+=(--cache-from "type=registry,ref=${stable}")
      cache_from_args+=(--cache-from "type=registry,ref=${versioned}")
    fi

    docker buildx build \
      --load \
      "${cache_from_args[@]}" \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      --build-arg "CARGO_INCREMENTAL=$CARGO_INCREMENTAL" \
      "${extra_args[@]}" \
      -t "$versioned" \
      "$context_dir"
  else
    docker build \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      --build-arg "CARGO_INCREMENTAL=$CARGO_INCREMENTAL" \
      "${extra_args[@]}" \
      -t "$versioned" \
      "$context_dir"
  fi
}

# Builds hit Docker Hub too (base image metadata, `--cache-from` reads the
# registry), so they flake the same way pushes do: a
# `DeadlineExceeded` on `load metadata for rust:1.88-slim` killed the
# frontend-agon build and everything queued after it. Retry only failures
# whose output looks like registry/network weather; a compile error fails
# identically every time and must surface on the first attempt.
build_with_retry() {
  local attempts="${BUILD_RETRIES:-3}"
  local delay=15
  local n=1
  local log
  log="$(mktemp)"
  while true; do
    if do_build_image "$@" 2>&1 | tee "$log"; then
      rm -f "$log"
      return 0
    fi
    if (( n >= attempts )) || ! grep -qE 'DeadlineExceeded|context deadline exceeded|i/o timeout|TLS handshake timeout|timeout awaiting response headers|connection reset by peer|unexpected EOF|failed to do request|429 Too Many Requests|503 Service Unavailable' "$log"; then
      rm -f "$log"
      return 1
    fi
    echo "  build failed on a registry/network error (attempt $n/$attempts); retrying in ${delay}s ..." >&2
    sleep "$delay"
    delay=$(( delay * 2 ))
    n=$(( n + 1 ))
  done
}

# Save the current $stable as the rollback tag BEFORE it moves. Fatal after
# retries, because moving $stable without a saved rollback would lose the
# previous release. A first-ever publish has no $stable, so nothing to save.
save_rollback() {
  local base_image="$1"
  local stable="$2"
  remote_digest "$stable" >/dev/null || return 0
  retag_remote "$stable" "${base_image}:${ROLLBACK_TAG}" \
    || die "could not push rollback tag ${base_image}:${ROLLBACK_TAG}; refusing to move $stable without it"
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

  local fingerprint src_tag=""
  fingerprint="$(source_fingerprint "$service" "$context_dir")" || fingerprint=""
  [[ -n "$fingerprint" ]] && src_tag="${base_image}:src-${fingerprint}"

  # Unchanged source: this exact tree was already built, smoke-tested and
  # pushed. Reuse that image instead of spending a full Rust build on it.
  local src_digest=""
  if [[ -n "$src_tag" && "$FORCE_REBUILD" != "1" ]] && src_digest="$(remote_digest "$src_tag")"; then
    local pinned pinned_digest=""
    pinned="$(compose_pinned_ref "$base_image")"
    [[ -n "$pinned" ]] && pinned_digest="$(remote_digest "$pinned" || true)"
    if [[ -n "$pinned_digest" && "$pinned_digest" == "$src_digest" ]]; then
      echo "  Source unchanged ($src_tag) and the compose already runs it; nothing to do."
      return 0
    fi
    echo "  Source unchanged ($src_tag); reusing that image without rebuilding."
    save_rollback "$base_image" "$stable"
    retag_remote "$src_tag" "$versioned" "$stable" \
      || die "could not tag $src_tag as $versioned/$stable"
    printf '%s\t%s\n' "$base_image" "$versioned" >>"$PUBLISHED_LOG"
    if [[ "$PUSH_LATEST" == "1" ]] && ! retag_remote "$src_tag" "$latest"; then
      echo "$latest" >>"$FAILED_LATEST_LOG"
    fi
    return 0
  fi

  save_rollback "$base_image" "$stable"

  local initial_cache_mode="cache"
  [[ "$NO_CACHE" == "1" ]] && initial_cache_mode="no-cache"

  build_with_retry "$initial_cache_mode" "$versioned" "$stable" "$context_dir" "$service"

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
    if [[ "$service" == "frontend-agon" ]]; then
      docker run --rm --entrypoint /bin/sh "$versioned" -lc \
        "grep -q '<title>Agon[ |<]' /web-dist/en-us/index.html && ! grep -qw 'AgonTrade' /web-dist/en-us/index.html" \
        || die "Agon build is missing the Agon title or still shows the raw AgonTrade token; refusing to publish $versioned"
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
        [ -f /web-dist/agontrade_frontend.js ] \
          || { echo "monolith glue /web-dist/agontrade_frontend.js is missing" >&2; exit 1; }
        [ -f /web-dist/agontrade_frontend_bg.wasm ] \
          || { echo "monolith wasm /web-dist/agontrade_frontend_bg.wasm is missing" >&2; exit 1; }
        ls /web-dist/snippets/*/inline0.js >/dev/null 2>&1 \
          || { echo "wasm-bindgen snippets/ missing from image (the 07-23 failure mode)" >&2; exit 1; }
        if ls /web-dist/assets/agontrade_frontend-*.js >/dev/null 2>&1; then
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
    build_with_retry "no-cache" "$versioned" "$stable" "$context_dir" "$service"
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

  # 🔥 Zero-downtime pointer switch, done on the registry (no layer re-push).
  # The src- tag rides along so the next run can skip this source.
  local pointer_tags=("$stable")
  [[ -n "$src_tag" ]] && pointer_tags+=("$src_tag")
  retag_remote "$versioned" "${pointer_tags[@]}" \
    || die "pushed $versioned but could not move $stable onto it; the deploy pointer is stale, re-run to retry"
  printf '%s\t%s\n' "$base_image" "$versioned" >>"$PUBLISHED_LOG"

  # `:latest` is a convenience alias, and by this point the versioned tag and
  # $stable are both already in the registry -- the release has effectively
  # shipped. Losing the alias to a registry hiccup is not a reason to abandon the
  # services still queued behind this one, so this one warns instead of aborting.
  # The summary at the end reports it with the command that fixes it.
  if [[ "$PUSH_LATEST" == "1" ]]; then
    if ! retag_remote "$versioned" "$latest"; then
      echo "$latest" >>"$FAILED_LATEST_LOG"
    fi
  fi
}

IFS=',' read -r -a selected_services <<< "$SERVICES"

dispatch_service() {
  local service="$1"
  case "$service" in
    frontend) build_and_push "frontend" "$frontend_image" "$ROOT_DIR/AgonTrade_Frontend" ;;
    frontend-agon) build_and_push "frontend-agon" "$agon_frontend_image" "$ROOT_DIR/AgonTrade_Frontend" ;;
    backend)  build_and_push "backend"  "$backend_image"  "$ROOT_DIR/AgonTrade_Bot" ;;
    agent)    build_and_push "agent"    "$agent_image"    "$ROOT_DIR/AgonTrade_Agent" ;;
    telegram) build_and_push "telegram" "$telegram_image" "$ROOT_DIR/AgonTrade_Telegram" ;;
    discord)  build_and_push "discord"  "$discord_image"  "$ROOT_DIR/AgonTrade_Discord" ;;
    arbitrage) build_and_push "arbitrage" "$arbitrage_image" "$ROOT_DIR/AgonTrade_Arbitrage" ;;
    *)        die "unknown service '$service'" ;;
  esac
}

if [[ "${PARALLEL_BUILDS:-0}" =~ ^[1-9][0-9]*$ ]]; then
  log_dir="$(mktemp -d -t agontrade-publish-XXXXXX)"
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
  sed "s|^\(.*\):latest\$|     docker buildx imagetools create -t \1:latest \1:${STABLE_TAG}|" "$FAILED_LATEST_LOG"
fi
