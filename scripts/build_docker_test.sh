#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/scripts/lib/docker_bootstrap.sh"

FRONTEND_IMAGE="${FAST_FRONTEND_IMAGE:-epochalquant-frontend:test}"
BACKEND_IMAGE="${FAST_BACKEND_IMAGE:-epochalquant-backend:test}"
AGENT_IMAGE="${FAST_AGENT_IMAGE:-epochalquant-agent:test}"

TARGET="${1:-all}"
NO_CACHE="${NO_CACHE:-0}"
PROGRESS="${DOCKER_PROGRESS:-auto}"
CARGO_INCREMENTAL="${CARGO_INCREMENTAL:-1}"

TARGET="$(printf '%s' "$TARGET" | tr -d '\r' | xargs)"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

ensure_docker_running

DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-1}"
[[ "$DOCKER_BUILDKIT" == "1" ]] || die "BuildKit is required by the optimized Dockerfiles. Set DOCKER_BUILDKIT=1."
docker buildx version >/dev/null 2>&1 || die "Docker Buildx is required for BuildKit cache mounts. Install the docker buildx plugin before building these images."
export DOCKER_BUILDKIT

build_image() {
  local image="$1"
  local context="$2"
  local service="$3"

  [[ -d "$context" ]] || die "build context not found: $context"

  local build_args=(-t "$image" --build-arg "CARGO_INCREMENTAL=$CARGO_INCREMENTAL")

  # `backend/src/blog.rs` embeds the root-level marketing articles at compile
  # time, while the frontend itself remains the primary Docker build context.
  [[ "$service" == "frontend" ]] && build_args+=(--build-context "marketing=$ROOT_DIR/marketing")

  build_args+=(--progress "$PROGRESS")

  if [[ "$NO_CACHE" == "1" ]]; then
    build_args+=(--no-cache)
  fi

  echo "----"
  echo "Building $image"
  echo "Context: $context"

  # Pull existing image for cache (speed boost)
  docker pull "$image" >/dev/null 2>&1 || true

  docker build "${build_args[@]}" "$context"

  local image_id
  image_id="$(docker image inspect "$image" --format '{{.Id}}' 2>/dev/null || true)"

  if [[ -z "$image_id" ]]; then
    die "build completed but image '$image' is missing"
  fi

  echo "Built image id: $image_id"
}

case "$TARGET" in
  none)
    echo "No image rebuild needed (target=none)."
    exit 0
    ;;
  all)
    # Build in parallel for speed
    build_image "$BACKEND_IMAGE" "$ROOT_DIR/EpochalQuant_Bot" backend &
    pid1=$!

    build_image "$FRONTEND_IMAGE" "$ROOT_DIR/EpochalQuant_Frontend" frontend &
    pid2=$!

    build_image "$AGENT_IMAGE" "$ROOT_DIR/EpochalQuant_Agent" agent &
    pid3=$!

    wait $pid1 $pid2 $pid3
    ;;
  backend)
    build_image "$BACKEND_IMAGE" "$ROOT_DIR/EpochalQuant_Bot" backend
    ;;
  frontend)
    build_image "$FRONTEND_IMAGE" "$ROOT_DIR/EpochalQuant_Frontend" frontend
    ;;
  agent)
    build_image "$AGENT_IMAGE" "$ROOT_DIR/EpochalQuant_Agent" agent
    ;;
  *)
    die "unknown target '$TARGET'. Use: all | backend | frontend | agent | none"
    ;;
esac

echo
echo "Fast test images ready:"
echo "  backend : $BACKEND_IMAGE"
echo "  frontend: $FRONTEND_IMAGE"
echo "  agent   : $AGENT_IMAGE"
