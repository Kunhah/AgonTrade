#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_MAIN="$ROOT_DIR/docker-compose.dokploy.yml"
COMPOSE_FAST="$ROOT_DIR/docker-compose.test-fast.yml"
ACTION="${1:-up}"

FAST_FRONTEND_IMAGE="${FAST_FRONTEND_IMAGE:-epochalquant-frontend:test}"
FAST_BACKEND_IMAGE="${FAST_BACKEND_IMAGE:-epochalquant-backend:test}"
FRONTEND_PORT="${FRONTEND_PORT:-8080}"
SERVICES="${SERVICES:-postgres cassandra valkey backend frontend}"
AUTO_BUILD="${AUTO_BUILD:-1}"
BUILD_TARGET="${BUILD_TARGET:-auto}"
HEALTH_TIMEOUT="${HEALTH_TIMEOUT:-90}"
HEALTH_INTERVAL="${HEALTH_INTERVAL:-2}"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

command -v docker >/dev/null 2>&1 || die "docker not found in PATH."
docker info >/dev/null 2>&1 || die "cannot access Docker daemon."

compose() {
  FAST_FRONTEND_IMAGE="$FAST_FRONTEND_IMAGE" \
  FAST_BACKEND_IMAGE="$FAST_BACKEND_IMAGE" \
  FRONTEND_PORT="$FRONTEND_PORT" \
  docker compose -f "$COMPOSE_MAIN" -f "$COMPOSE_FAST" "$@"
}

wait_for_frontend_health() {
  local timeout="$HEALTH_TIMEOUT"
  local interval="$HEALTH_INTERVAL"
  local deadline=$((SECONDS + timeout))
  local health_url="http://localhost:${FRONTEND_PORT}/health"
  local root_url="http://localhost:${FRONTEND_PORT}/"

  if ! command -v curl >/dev/null 2>&1; then
    echo "WARN: curl not found in PATH; skipping frontend HTTP health probe."
    return 0
  fi

  echo "Waiting for frontend health (timeout: ${timeout}s)..."
  while [ "$SECONDS" -lt "$deadline" ]; do
    local frontend_id
    frontend_id="$(compose ps -q frontend 2>/dev/null || true)"

    if [ -n "$frontend_id" ]; then
      local state restarting exit_code
      state="$(docker inspect -f '{{.State.Status}}' "$frontend_id" 2>/dev/null || true)"
      restarting="$(docker inspect -f '{{.State.Restarting}}' "$frontend_id" 2>/dev/null || true)"
      exit_code="$(docker inspect -f '{{.State.ExitCode}}' "$frontend_id" 2>/dev/null || true)"

      if [ "$state" = "exited" ] || [ "$restarting" = "true" ]; then
        echo "Frontend container state: status=${state:-unknown} restarting=${restarting:-unknown} exit_code=${exit_code:-unknown}"
      fi
    fi

    local code
    code="$(curl -s -o /dev/null -w "%{http_code}" "$health_url" || true)"
    if [[ "$code" =~ ^[23][0-9][0-9]$ ]]; then
      echo "Frontend health check passed at $health_url (HTTP $code)."
      return 0
    fi

    code="$(curl -s -o /dev/null -w "%{http_code}" "$root_url" || true)"
    if [[ "$code" =~ ^[23][0-9][0-9]$ ]]; then
      echo "Frontend responded at $root_url (HTTP $code)."
      return 0
    fi

    sleep "$interval"
  done

  echo "Frontend did not become healthy within ${timeout}s."
  compose ps frontend || true
  compose logs --tail 120 frontend || true
  return 1
}

detect_build_target() {
  local changed
  local backend_changed=0
  local frontend_changed=0
  local unknown_changed=0

  changed="$(
    {
      git -C "$ROOT_DIR" status --porcelain 2>/dev/null || true
    } | awk '{print $2}' \
      | sed -e 's#^"##' -e 's#"$##' -e 's# -> .*##'
  )"

  if [[ -z "${changed// }" ]]; then
    echo "none"
    return
  fi

  while IFS= read -r file; do
    [[ -z "$file" ]] && continue
    case "$file" in
      EpochalQuant_Bot/*|proto/*)
        backend_changed=1
        ;;
      EpochalQuant_Frontend/*|web-dist/*)
        frontend_changed=1
        ;;
      *)
        unknown_changed=1
        ;;
    esac
  done <<< "$changed"

  if [[ "$unknown_changed" == "1" ]]; then
    echo "all"
    return
  fi
  if [[ "$backend_changed" == "1" && "$frontend_changed" == "1" ]]; then
    echo "all"
    return
  fi
  if [[ "$backend_changed" == "1" ]]; then
    echo "backend"
    return
  fi
  if [[ "$frontend_changed" == "1" ]]; then
    echo "frontend"
    return
  fi
  echo "none"
}

resolve_build_target() {
  if [[ "$BUILD_TARGET" == "auto" ]]; then
    detect_build_target
  else
    echo "$BUILD_TARGET"
  fi
}

normalize_target() {
  printf '%s' "$1" | tr -d '\r' | xargs
}

case "$ACTION" in
  up)
    if [[ "$AUTO_BUILD" == "1" ]]; then
      TARGET="$(normalize_target "$(resolve_build_target)")"
      echo "Build target: $TARGET"
      "$ROOT_DIR/scripts/build_docker_test.sh" "$TARGET"
    fi
    compose up -d $SERVICES
    compose ps
    wait_for_frontend_health || die "frontend failed health probe."
    echo
    echo "Frontend: http://localhost:${FRONTEND_PORT}"
    ;;
  rebuild)
    TARGET="$(normalize_target "$(resolve_build_target)")"
    echo "Build target: $TARGET"
    "$ROOT_DIR/scripts/build_docker_test.sh" "$TARGET"
    compose up -d $SERVICES
    compose ps
    wait_for_frontend_health || die "frontend failed health probe."
    ;;
  down)
    compose down
    ;;
  restart)
    compose restart $SERVICES
    compose ps
    ;;
  logs)
    compose logs -f --tail "${TAIL:-200}" ${LOG_SERVICES:-backend frontend}
    ;;
  ps|status)
    compose ps
    ;;
  *)
    cat <<EOF
Usage: $(basename "$0") [up|rebuild|down|restart|logs|ps]

Environment:
  FAST_FRONTEND_IMAGE (default: epochalquant-frontend:test)
  FAST_BACKEND_IMAGE  (default: epochalquant-backend:test)
  FRONTEND_PORT       (default: 8080)
  SERVICES            (default: "postgres cassandra valkey backend frontend")
  AUTO_BUILD          (default: 1)
  BUILD_TARGET        (default: auto; auto|all|frontend|backend|none)
  LOG_SERVICES        (default: "backend frontend")
  TAIL                (default: 200)
  HEALTH_TIMEOUT      (default: 90; seconds to wait for frontend health probe)
  HEALTH_INTERVAL     (default: 2; seconds between probe attempts)
EOF
    exit 1
    ;;
esac
