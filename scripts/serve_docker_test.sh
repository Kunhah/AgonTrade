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

compose_up_resilient() {
  local log_file status
  log_file="$(mktemp)"

  set +e
  compose up -d --force-recreate "$@" >"$log_file" 2>&1
  status=$?
  set -e

  cat "$log_file"

  if [[ $status -eq 0 ]]; then
    rm -f "$log_file"
    return 0
  fi

  if rg -q "No such container|already in use by container|Error when allocating new name|Conflict\. The container name" "$log_file"; then
    echo "Detected stale/conflicting Docker Compose container state. Cleaning project containers and retrying once..."
    compose down --remove-orphans || true
    compose up -d --force-recreate "$@"
    rm -f "$log_file"
    return 0
  fi

  rm -f "$log_file"
  return $status
}

expected_image_id() {
  local image="$1"
  docker image inspect "$image" --format '{{.Id}}' 2>/dev/null || true
}

service_container_id() {
  local service="$1"
  compose ps -q "$service" 2>/dev/null || true
}

container_image_id() {
  local container_id="$1"
  docker inspect -f '{{.Image}}' "$container_id" 2>/dev/null || true
}

verify_service_image() {
  local service="$1"
  local image="$2"
  local expected_id container_id actual_id

  expected_id="$(expected_image_id "$image")"
  [[ -n "$expected_id" ]] || die "expected image '$image' is missing locally."

  container_id="$(service_container_id "$service")"
  [[ -n "$container_id" ]] || die "service '$service' is not running."

  actual_id="$(container_image_id "$container_id")"
  [[ -n "$actual_id" ]] || die "could not inspect container image for service '$service'."

  if [[ "$expected_id" != "$actual_id" ]]; then
    echo "Service '$service' is stale."
    echo "  expected image: $image"
    echo "  expected id   : $expected_id"
    echo "  running id    : $actual_id"
    die "service '$service' is not using the latest test image"
  fi
}

verify_runtime_images() {
  verify_service_image frontend "$FAST_FRONTEND_IMAGE"
  verify_service_image backend "$FAST_BACKEND_IMAGE"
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
    compose_up_resilient $SERVICES
    compose ps
    verify_runtime_images
    wait_for_frontend_health || die "frontend failed health probe."
    echo
    echo "Frontend: http://localhost:${FRONTEND_PORT}"
    ;;
  rebuild)
    TARGET="$(normalize_target "$(resolve_build_target)")"
    echo "Build target: $TARGET"
    "$ROOT_DIR/scripts/build_docker_test.sh" "$TARGET"
    compose_up_resilient $SERVICES
    compose ps
    verify_runtime_images
    wait_for_frontend_health || die "frontend failed health probe."
    ;;
  down)
    compose down
    ;;
  restart)
    compose_up_resilient $SERVICES
    compose ps
    verify_runtime_images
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
