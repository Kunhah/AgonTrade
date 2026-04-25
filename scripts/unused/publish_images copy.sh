#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/lib/docker_bootstrap.sh"
ensure_docker_running

# Publishes all service images to GHCR.
# Login first if needed: `docker login ghcr.io -u <user>` (required when pushing to GHCR).
# Tag behavior:
# - By default, uses the tag embedded in each KAIROS_*_IMAGE (e.g., :latest).
# - Set IMAGE_TAG to override the tag for all images (e.g., IMAGE_TAG=sha-123).
# Rollback behavior:
# - If the target image tag already exists, it is retagged as :previous and pushed.
# - On a failed deploy, point Dokploy to `...:previous` to roll back quickly.

IMAGE_TAG=${IMAGE_TAG:-}
ROLLBACK_TAG=${ROLLBACK_TAG:-previous}

frontend_image=${KAIROS_FRONTEND_IMAGE:-ghcr.io/kunhah/epochalquant-frontend:latest}
backend_image=${KAIROS_BACKEND_IMAGE:-ghcr.io/kunhah/epochalquant-backend:latest}
telegram_image=${KAIROS_TELEGRAM_IMAGE:-ghcr.io/kunhah/epochalquant-telegram:latest}
discord_image=${KAIROS_DISCORD_IMAGE:-ghcr.io/kunhah/epochalquant-discord:latest}

build_and_push() {
  local image="$1"
  local context_dir="$2"

  local target_image="$image"
  local base_image="$image"

  if [[ -n "$IMAGE_TAG" ]]; then
    base_image="${image%:*}"
    target_image="${base_image}:${IMAGE_TAG}"
  else
    base_image="${image%:*}"
  fi

  if docker pull "$target_image" >/dev/null 2>&1; then
    docker tag "$target_image" "${base_image}:${ROLLBACK_TAG}"
    docker push "${base_image}:${ROLLBACK_TAG}"
  fi

  docker build -t "$target_image" "$context_dir"
  docker push "$target_image"
}

build_and_push "$frontend_image" "EpochalQuant_Frontend"
build_and_push "$backend_image" "EpochalQuant_Bot"
build_and_push "$telegram_image" "EpochalQuant_Telegram"
build_and_push "$discord_image" "EpochalQuant_Discord"
