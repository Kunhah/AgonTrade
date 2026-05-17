#!/usr/bin/env bash
# Run THIS on the VPS while bot_capacity.py runs from your laptop.
# It tails backend logs for the one log line that actually tells you
# whether the bot signal loop is keeping up, and prints docker stats
# alongside.
#
# Usage:
#   bash loadtest/observe_backend.sh
#   BACKEND_CONTAINER=backend-green bash loadtest/observe_backend.sh
#
# What to watch:
#   - CPU% on the backend container in `docker stats`. If it pins at
#     the cgroup limit (e.g. 50% of one core when cpus=0.5) for the
#     whole kline tick, the strategy.analyze() loop is the bottleneck.
#   - The "lagged on broadcast" warning. First time it appears = the
#     ceiling for the current strategy config + container size.
#   - "active_bots=" lines from the reconcile loop — confirms the bots
#     you created are being picked up.

set -u

# Auto-detect the backend container. The split blue/green deploy uses
# `backend-blue`/`backend-green`; the monolithic docker-compose.dokploy.yml
# uses Dokploy-generated names like `eq-full-stack-ibvubd-backend-1`.
# Either works — first running match wins. Override with BACKEND_CONTAINER.
if [[ -z "${BACKEND_CONTAINER:-}" ]]; then
  BACKEND_CONTAINER="$(docker ps --format '{{.Names}}' \
    | grep -E '(^|[-_])backend([-_]|$)' \
    | grep -v -E 'frontend|telegram|discord' \
    | head -n1 || true)"
fi

if [[ -z "$BACKEND_CONTAINER" ]] \
   || ! docker inspect -f '{{.State.Running}}' "$BACKEND_CONTAINER" 2>/dev/null | grep -q true; then
  echo "[observe] no running backend container found" >&2
  echo "[observe] candidates seen by docker ps:" >&2
  docker ps --format '  {{.Names}}' >&2
  echo "[observe] override with: BACKEND_CONTAINER=<name> $0" >&2
  exit 1
fi

echo "[observe] auto-detected backend container: ${BACKEND_CONTAINER}"

echo "==> Observing backend container: ${BACKEND_CONTAINER}"
echo "==> Press Ctrl-C to stop."
echo

# Periodic docker stats snapshot (one line every 5s) in the background.
(
  while true; do
    docker stats --no-stream --format \
      "stats $(date -u +%H:%M:%S)  ${BACKEND_CONTAINER}  cpu={{.CPUPerc}}  mem={{.MemUsage}}  net={{.NetIO}}" \
      "$BACKEND_CONTAINER" 2>/dev/null
    sleep 5
  done
) &
STATS_PID=$!
trap 'kill $STATS_PID 2>/dev/null; exit' INT TERM EXIT

# Live tail of just the interesting lines: broadcast lag, reconcile,
# active bot count, panics.
docker logs --tail=20 --follow "$BACKEND_CONTAINER" 2>&1 \
  | grep --line-buffered -iE \
      'lagged on broadcast|reconcile|active_bots|panicked|ERROR|deadlock' \
  || true
