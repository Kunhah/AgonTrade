#!/usr/bin/env bash
set -euo pipefail

IMAGE_TAG=${IMAGE_TAG:-}
ROLLBACK_TAG=${ROLLBACK_TAG:-previous}
STABLE_TAG=${STABLE_TAG:-stable}

SERVICES=${SERVICES:-frontend,backend,agent,telegram,discord}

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

  local build_args=(-t "$versioned" --build-arg "CARGO_INCREMENTAL=$CARGO_INCREMENTAL")

  [[ "$NO_CACHE" == "1" ]] && build_args+=(--no-cache)

  if [[ "$USE_BUILDX" == "1" ]] || \
     ([[ "$USE_BUILDX" == "auto" ]] && docker buildx version >/dev/null 2>&1); then

    docker buildx build \
      --load \
      --pull \
      --cache-from "type=registry,ref=${stable}" \
      --cache-from "type=registry,ref=${versioned}" \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      "${build_args[@]}" \
      "$context_dir"
  else
    docker build \
      --pull \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      "${build_args[@]}" \
      "$context_dir"
  fi

  # ✅ Keep your frontend safety checks intact
  if [[ "$service" == "frontend" && "$VERIFY_FRONTEND" == "1" ]]; then
    docker run --rm --entrypoint /bin/sh "$versioned" -lc \
      "grep -R 'Confirm password' /web-dist/en-us/register/index.html >/dev/null" \
      || die "frontend validation failed"

    docker run --rm --entrypoint /bin/sh "$versioned" -lc \
      "! grep -R 'Register &#38; Credit Affiliate' /web-dist/en-us/register/index.html >/dev/null" \
      || die "old UI detected"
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
