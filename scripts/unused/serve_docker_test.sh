#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/scripts/lib/docker_bootstrap.sh"

COMPOSE_MAIN="$ROOT_DIR/docker-compose.dokploy.yml"
COMPOSE_FAST="$ROOT_DIR/docker-compose.test-fast.yml"

ACTION="${1:-up}"

FAST_FRONTEND_IMAGE="${FAST_FRONTEND_IMAGE:-epochalquant-frontend:test}"
FAST_BACKEND_IMAGE="${FAST_BACKEND_IMAGE:-epochalquant-backend:test}"
FAST_AGENT_IMAGE="${FAST_AGENT_IMAGE:-epochalquant-agent:test}"

FRONTEND_PORT="${FRONTEND_PORT:-8080}"
SERVICES="${SERVICES:-postgres cassandra valkey backend frontend agent}"

AUTO_BUILD="${AUTO_BUILD:-1}"
BUILD_TARGET="${BUILD_TARGET:-auto}"

HEALTH_TIMEOUT="${HEALTH_TIMEOUT:-90}"
HEALTH_INTERVAL="${HEALTH_INTERVAL:-2}"

# 🔥 NEW
HOT_RELOAD_INTERVAL="${HOT_RELOAD_INTERVAL:-2}"
PARTIAL_RESTART="${PARTIAL_RESTART:-1}"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

ensure_docker_running

compose() {
  FAST_FRONTEND_IMAGE="$FAST_FRONTEND_IMAGE" \
  FAST_BACKEND_IMAGE="$FAST_BACKEND_IMAGE" \
  FAST_AGENT_IMAGE="$FAST_AGENT_IMAGE" \
  FRONTEND_PORT="$FRONTEND_PORT" \
  docker compose -f "$COMPOSE_MAIN" -f "$COMPOSE_FAST" "$@"
}

wait_for_frontend_health() {
  local url waited
  url="http://localhost:${FRONTEND_PORT}/health"
  waited=0

  while (( waited < HEALTH_TIMEOUT )); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi

    sleep "$HEALTH_INTERVAL"
    waited=$((waited + HEALTH_INTERVAL))
  done

  echo "Frontend health probe failed: $url" >&2
  return 1
}

# -------------------------------
# 🚀 RESILIENT UP (UNCHANGED)
# -------------------------------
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
    echo "Detected stale/conflicting Docker Compose container state. Cleaning..."
    compose down --remove-orphans || true
    compose up -d --force-recreate "$@"
    rm -f "$log_file"
    return 0
  fi

  rm -f "$log_file"
  return $status
}

# -------------------------------
# 🔒 IMAGE CONSISTENCY (UNCHANGED + AGENT)
# -------------------------------
expected_image_id() {
  docker image inspect "$1" --format '{{.Id}}' 2>/dev/null || true
}

service_container_id() {
  compose ps -q "$1" 2>/dev/null || true
}

container_image_id() {
  docker inspect -f '{{.Image}}' "$1" 2>/dev/null || true
}

verify_service_image() {
  local service="$1"
  local image="$2"

  local expected_id
  expected_id="$(expected_image_id "$image")"
  [[ -n "$expected_id" ]] || die "expected image '$image' missing"

  local container_id
  container_id="$(service_container_id "$service")"
  [[ -n "$container_id" ]] || die "service '$service' not running"

  local actual_id
  actual_id="$(container_image_id "$container_id")"
  [[ -n "$actual_id" ]] || die "inspect failed for '$service'"

  if [[ "$expected_id" != "$actual_id" ]]; then
    echo "Service '$service' is STALE"
    echo "Expected: $expected_id"
    echo "Actual  : $actual_id"
    die "stale container detected"
  fi
}

verify_runtime_images() {
  verify_service_image frontend "$FAST_FRONTEND_IMAGE"
  verify_service_image backend "$FAST_BACKEND_IMAGE"
  verify_service_image agent "$FAST_AGENT_IMAGE"
}

recreate_service() {
  local service="$1"
  compose up -d --no-deps --force-recreate "$service"
}

# -------------------------------
# 🧠 BUILD TARGET DETECTION (UNCHANGED)
# -------------------------------
detect_build_target() {
  local changed backend_changed=0 frontend_changed=0 agent_changed=0 unknown_changed=0

  changed="$(
    git -C "$ROOT_DIR" status --porcelain 2>/dev/null || true
  )"

  [[ -z "${changed// }" ]] && { echo "none"; return; }

  while IFS= read -r line; do
    file="$(echo "$line" | awk '{print $2}')"
    case "$file" in
      EpochalQuant_Bot|EpochalQuant_Bot/*|proto|proto/*) backend_changed=1 ;;
      EpochalQuant_Frontend|EpochalQuant_Frontend/*) frontend_changed=1 ;;
      EpochalQuant_Agent|EpochalQuant_Agent/*) agent_changed=1 ;;
      *) unknown_changed=1 ;;
    esac
  done <<< "$changed"

  [[ "$unknown_changed" == "1" ]] && echo "all" && return
  if (( backend_changed + frontend_changed + agent_changed > 1 )); then
    echo "all"
    return
  fi

  [[ "$backend_changed" == "1" ]] && echo "backend" && return
  [[ "$frontend_changed" == "1" ]] && echo "frontend" && return
  [[ "$agent_changed" == "1" ]] && echo "agent" && return

  echo "none"
}

resolve_build_target() {
  [[ "$BUILD_TARGET" == "auto" ]] && detect_build_target || echo "$BUILD_TARGET"
}

normalize_target() {
  printf '%s' "$1" | tr -d '\r' | xargs
}

# -------------------------------
# 🔥 HOT RELOAD LOOP (NEW)
# -------------------------------
hot_reload_loop() {
  echo "🔥 Hot reload mode (interval: ${HOT_RELOAD_INTERVAL}s)"

  while true; do
    TARGET="$(normalize_target "$(resolve_build_target)")"

    if [[ "$TARGET" != "none" ]]; then
      echo "Detected changes → rebuilding ($TARGET)"
      "$ROOT_DIR/scripts/build_docker_test.sh" "$TARGET"

      if [[ "$PARTIAL_RESTART" == "1" ]]; then
        echo "Recreating affected services with freshly built images..."

        case "$TARGET" in
          backend) recreate_service backend ;;
          frontend) recreate_service frontend ;;
          agent) recreate_service agent ;;
          all) compose_up_resilient $SERVICES ;;
        esac
      else
        compose_up_resilient $SERVICES
      fi

      verify_runtime_images
    fi

    sleep "$HOT_RELOAD_INTERVAL"
  done
}

# -------------------------------
# 🎯 ACTIONS
# -------------------------------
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
    wait_for_frontend_health || die "frontend failed health probe"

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
    wait_for_frontend_health || die "frontend failed health probe"
    ;;

  dev|watch)
    hot_reload_loop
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
    compose logs -f --tail "${TAIL:-200}" ${LOG_SERVICES:-backend frontend agent}
    ;;

  ps|status)
    compose ps
    ;;

  *)
    cat <<EOF
Usage: $(basename "$0") [up|rebuild|dev|watch|down|restart|logs|ps]

🔥 Dev mode:
  dev / watch → hot reload loop (auto rebuild + restart)

Environment:
  AUTO_BUILD=1
  BUILD_TARGET=auto|all|frontend|backend|agent|none
  HOT_RELOAD_INTERVAL=2
  PARTIAL_RESTART=1
EOF
    exit 1
    ;;
esac
