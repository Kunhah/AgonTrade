#!/usr/bin/env bash
set -euo pipefail

# Publishes all service images to Docker Hub (or any registry in image name).
# Login first if needed: `docker login`.
# Tag behavior:
# - By default, uses the tag embedded in each *_IMAGE (e.g., :latest).
# - Set IMAGE_TAG to override the tag for all images (e.g., IMAGE_TAG=sha-123).
# Rollback behavior:
# - If the target image tag already exists, it is retagged as :previous and pushed.
# - On a failed deploy, point Dokploy to `...:previous` to roll back quickly.

IMAGE_TAG=${IMAGE_TAG:-}
ROLLBACK_TAG=${ROLLBACK_TAG:-previous}
SERVICES=${SERVICES:-frontend,backend,telegram,discord}
NO_CACHE=${NO_CACHE:-0}
VERIFY_FRONTEND=${VERIFY_FRONTEND:-1}
USE_BUILDX=${USE_BUILDX:-auto}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Prefer current Dokploy variable names, keep legacy KAIROS_* fallback.
frontend_image=${EPOCHALQUANT_FRONTEND_IMAGE:-${KAIROS_FRONTEND_IMAGE:-docker.io/kunhah/epochalquant-frontend:latest}}
backend_image=${EPOCHALQUANT_BACKEND_IMAGE:-${KAIROS_BACKEND_IMAGE:-docker.io/kunhah/epochalquant-backend:latest}}
telegram_image=${EPOCHALQUANT_TELEGRAM_IMAGE:-${KAIROS_TELEGRAM_IMAGE:-docker.io/kunhah/epochalquant-telegram:latest}}
discord_image=${EPOCHALQUANT_DISCORD_IMAGE:-${KAIROS_DISCORD_IMAGE:-docker.io/kunhah/epochalquant-discord:latest}}

die() {
  echo "ERROR: $*" >&2
  exit 1
}

command -v docker >/dev/null 2>&1 || die "docker not found in PATH."
docker info >/dev/null 2>&1 || die "cannot access Docker daemon. Is Docker running and is your user in the docker group?"

build_and_push() {
  local service="$1"
  local image="$2"
  local context_dir="$3"

  local target_image="$image"
  local base_image="$image"

  if [[ -n "$IMAGE_TAG" ]]; then
    base_image="${image%:*}"
    target_image="${base_image}:${IMAGE_TAG}"
  else
    base_image="${image%:*}"
  fi

  [[ -d "$context_dir" ]] || die "build context not found: $context_dir"

  echo "----"
  echo "Service : $service"
  echo "Building: $target_image"
  echo "Context : $context_dir"

  # Pull latest target image to seed layer cache and maintain rollback flow.
  if docker pull "$target_image" >/dev/null 2>&1; then
    echo "Using remote cache source: $target_image"
    docker tag "$target_image" "${base_image}:${ROLLBACK_TAG}"
    docker push "${base_image}:${ROLLBACK_TAG}"
  fi

  local build_args=(-t "$target_image")
  if [[ "$NO_CACHE" == "1" ]]; then
    build_args+=(--no-cache)
  fi

  # Prefer buildx for better cache reuse (falls back to classic builder).
  local use_buildx=0
  if [[ "$USE_BUILDX" == "1" ]]; then
    use_buildx=1
  elif [[ "$USE_BUILDX" == "auto" ]] && docker buildx version >/dev/null 2>&1; then
    use_buildx=1
  fi

  if [[ "$use_buildx" == "1" ]]; then
    echo "Builder: buildx (cache-from registry)"
    docker buildx build \
      --load \
      --cache-from "type=registry,ref=${target_image}" \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      "${build_args[@]}" \
      "$context_dir"
  else
    echo "Builder: classic docker build"
    DOCKER_BUILDKIT=1 docker build \
      --build-arg BUILDKIT_INLINE_CACHE=1 \
      "${build_args[@]}" \
      "$context_dir"
  fi

  if [[ "$service" == "frontend" && "$VERIFY_FRONTEND" == "1" ]]; then
    echo "Verifying frontend artifact content..."
    docker run --rm --entrypoint /bin/sh "$target_image" -lc \
      "grep -R -n 'Confirm password' /web-dist/en-us/register/index.html >/dev/null" \
      || die "frontend verification failed: 'Confirm password' not found in built image"
    docker run --rm --entrypoint /bin/sh "$target_image" -lc \
      "! grep -R -n 'Register &#38; Credit Affiliate' /web-dist/en-us/register/index.html >/dev/null" \
      || die "frontend verification failed: old register text still found in built image"
  fi

  docker push "$target_image"
}

IFS=',' read -r -a selected_services <<< "$SERVICES"
for service in "${selected_services[@]}"; do
  case "$service" in
    frontend)
      build_and_push "frontend" "$frontend_image" "$ROOT_DIR/EpochalQuant_Frontend"
      ;;
    backend)
      build_and_push "backend" "$backend_image" "$ROOT_DIR/EpochalQuant_Bot"
      ;;
    telegram)
      build_and_push "telegram" "$telegram_image" "$ROOT_DIR/EpochalQuant_Telegram"
      ;;
    discord)
      build_and_push "discord" "$discord_image" "$ROOT_DIR/EpochalQuant_Discord"
      ;;
    *)
      die "unknown service '$service'. Use comma-separated values from: frontend,backend,telegram,discord"
      ;;
  esac
done
