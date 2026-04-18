#!/usr/bin/env bash

docker_bootstrap_log() {
  echo "[docker] $*"
}

docker_daemon_ready() {
  docker info >/dev/null 2>&1
}

run_docker_start_cmd() {
  if "$@" >/dev/null 2>&1; then
    docker_bootstrap_log "Started Docker via: $*"
    return 0
  fi
  return 1
}

attempt_start_docker() {
  local uid
  uid="${EUID:-$(id -u)}"

  if [[ "$uid" -eq 0 ]]; then
    run_docker_start_cmd systemctl start docker.socket && return 0
    run_docker_start_cmd systemctl start docker.service && return 0
  elif command -v sudo >/dev/null 2>&1; then
    run_docker_start_cmd sudo -n systemctl start docker.socket && return 0
    run_docker_start_cmd sudo -n systemctl start docker.service && return 0
  fi

  return 1
}

docker_start_hint() {
  local uid
  uid="${EUID:-$(id -u)}"

  if [[ "$uid" -eq 0 ]]; then
    echo "Run: systemctl start docker.service"
    return
  fi

  if command -v sudo >/dev/null 2>&1; then
    echo "Run: sudo systemctl start docker.service"
    return
  fi

  echo "Run as root: systemctl start docker.service"
}

ensure_docker_running() {
  local timeout waited interval
  timeout="${DOCKER_START_TIMEOUT:-60}"
  interval="${DOCKER_START_INTERVAL:-2}"

  command -v docker >/dev/null 2>&1 || {
    echo "ERROR: docker not found in PATH." >&2
    exit 1
  }

  if docker_daemon_ready; then
    return 0
  fi

  docker_bootstrap_log "Docker daemon unavailable; attempting to start it."
  attempt_start_docker || docker_bootstrap_log "Automatic start requires systemd access to docker.service or docker.socket."

  waited=0
  while (( waited < timeout )); do
    if docker_daemon_ready; then
      docker_bootstrap_log "Docker daemon is ready."
      return 0
    fi
    sleep "$interval"
    waited=$((waited + interval))
  done

  echo "ERROR: cannot access Docker daemon after waiting ${timeout}s." >&2
  echo "ERROR: $(docker_start_hint)" >&2
  exit 1
}
