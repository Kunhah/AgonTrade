#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRONTEND_IMAGE="${FAST_FRONTEND_IMAGE:-epochalquant-frontend:test}"
BACKEND_IMAGE="${FAST_BACKEND_IMAGE:-epochalquant-backend:test}"
TARGET="${1:-all}"
NO_CACHE="${NO_CACHE:-0}"
PROGRESS="${DOCKER_PROGRESS:-auto}"

# Normalize accidental whitespace/CRLF from env/shell wrappers.
TARGET="$(printf '%s' "$TARGET" | tr -d '\r' | xargs)"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

command -v docker >/dev/null 2>&1 || die "docker not found in PATH."
docker info >/dev/null 2>&1 || die "cannot access Docker daemon."

# Fast path uses BuildKit when available, but falls back to classic builder
# for environments missing docker buildx.
DOCKER_BUILDKIT="${DOCKER_BUILDKIT:-1}"
if [[ "$DOCKER_BUILDKIT" == "1" ]]; then
  if ! docker buildx version >/dev/null 2>&1; then
    echo "WARN: docker buildx is unavailable; falling back to classic docker build."
    DOCKER_BUILDKIT=0
  fi
fi
export DOCKER_BUILDKIT

build_image() {
  local image="$1"
  local context="$2"
  local build_args=(-t "$image")
  if [[ "$DOCKER_BUILDKIT" == "1" ]]; then
    build_args+=(--progress "$PROGRESS")
  fi
  if [[ "$NO_CACHE" == "1" ]]; then
    build_args+=(--no-cache)
  fi

  echo "----"
  echo "Building $image"
  echo "Context: $context"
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
    build_image "$BACKEND_IMAGE" "$ROOT_DIR/EpochalQuant_Bot"
    build_image "$FRONTEND_IMAGE" "$ROOT_DIR/EpochalQuant_Frontend"
    ;;
  backend)
    build_image "$BACKEND_IMAGE" "$ROOT_DIR/EpochalQuant_Bot"
    ;;
  frontend)
    build_image "$FRONTEND_IMAGE" "$ROOT_DIR/EpochalQuant_Frontend"
    ;;
  *)
    die "unknown target '$TARGET'. Use: all | backend | frontend | none"
    ;;
esac

echo
echo "Fast test images ready:"
echo "  backend : $BACKEND_IMAGE"
echo "  frontend: $FRONTEND_IMAGE"
