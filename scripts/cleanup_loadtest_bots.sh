#!/usr/bin/env bash
# Safety-net cleanup for orphaned load-test bots.
#
# bot_capacity.py creates trading bots whose name starts with
# `loadtest_bot_`. The script has its own teardown mode, but if you
# Ctrl-C through SIGKILL, lose the state file, or get hit by a network
# blip before teardown, those bots stay live and keep burning backend
# CPU on every kline tick.
#
# This is the belt-and-suspenders catch-all. It runs from cron on the
# VPS, finds any `loadtest_bot_*` row in Cassandra older than
# AGE_THRESHOLD_HOURS, and deletes it.
#
# Cron suggestion (every day at 3:15 UTC):
#   15 3 * * * /opt/EpochalQuant/scripts/cleanup_loadtest_bots.sh \
#     >>/var/log/cleanup_loadtest_bots.log 2>&1
#
# Env (all optional):
#   CASSANDRA_CONTAINER     default cassandra
#   CASSANDRA_KEYSPACE      default epochalquant
#   AGE_THRESHOLD_HOURS     default 24  (won't touch bots younger than this —
#                                        in case a test is currently running)
#   DRY_RUN                 set to "1" to log what would be deleted without
#                           actually deleting. Recommended on first install.
#   BOT_NAME_PREFIX         default "loadtest_bot_"

set -euo pipefail

CONTAINER="${CASSANDRA_CONTAINER:-cassandra}"
KEYSPACE="${CASSANDRA_KEYSPACE:-epochalquant}"
AGE_HOURS="${AGE_THRESHOLD_HOURS:-24}"
PREFIX="${BOT_NAME_PREFIX:-loadtest_bot_}"
DRY_RUN="${DRY_RUN:-0}"

log() {
  echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] [cleanup_loadtest_bots] $*"
}

if ! docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null | grep -q true; then
  log "container ${CONTAINER} not running — nothing to do"
  exit 0
fi

# Cassandra writetime() returns microseconds since epoch.
# Threshold = (now - AGE_HOURS) in microseconds.
NOW_MS=$(date -u +%s%3N)
THRESHOLD_US=$(( (NOW_MS - AGE_HOURS * 3600 * 1000) * 1000 ))

log "scanning ${KEYSPACE}.trading_bots for name LIKE '${PREFIX}%' older than ${AGE_HOURS}h"
log "threshold writetime (microseconds since epoch): ${THRESHOLD_US}"

TMPFILE="$(mktemp)"
trap 'rm -f "$TMPFILE"' EXIT

# ALLOW FILTERING is fine here — this runs once a day, off-hours, and
# the table isn't large in practice.
docker exec "$CONTAINER" cqlsh -k "$KEYSPACE" \
  -e "SELECT user_id, bot_id, name, writetime(name) FROM trading_bots ;" \
  > "$TMPFILE" 2>&1 || {
    log "cqlsh failed:"
    cat "$TMPFILE" >&2
    exit 1
  }

# Parse cqlsh output. cqlsh table format:
#   user_id | bot_id | name | writetime(name)
#   ----------+--------+---------+-------------------
#   <uuid>   | <uuid> | name   | 1747345...
# Strip the header and divider, split on '|', trim whitespace.
deleted=0
skipped=0
errors=0

while IFS='|' read -r user_id bot_id name wtime _rest; do
  user_id="$(echo "$user_id" | xargs)"
  bot_id="$(echo "$bot_id"   | xargs)"
  name="$(echo "$name"       | xargs)"
  wtime="$(echo "$wtime"     | xargs)"

  # Skip cqlsh header / divider lines and anything that doesn't parse.
  [[ -z "$user_id" || "$user_id" == "user_id" ]] && continue
  [[ "$user_id" == *"---"* ]] && continue
  [[ "$name" != "${PREFIX}"* ]] && continue
  [[ ! "$wtime" =~ ^[0-9]+$ ]] && continue

  if (( wtime >= THRESHOLD_US )); then
    skipped=$((skipped + 1))
    continue
  fi

  if [[ "$DRY_RUN" == "1" ]]; then
    log "DRY_RUN would delete: user_id=${user_id} bot_id=${bot_id} name=${name}"
    deleted=$((deleted + 1))
    continue
  fi

  if docker exec "$CONTAINER" cqlsh -k "$KEYSPACE" \
       -e "DELETE FROM trading_bots WHERE user_id = ${user_id} AND bot_id = ${bot_id};" \
       >/dev/null 2>&1; then
    deleted=$((deleted + 1))
  else
    errors=$((errors + 1))
    log "ERROR deleting user_id=${user_id} bot_id=${bot_id}"
  fi
done < "$TMPFILE"

log "done. deleted=${deleted} skipped_too_young=${skipped} errors=${errors} dry_run=${DRY_RUN}"

# Note: this script deliberately doesn't touch Valkey. The bot cache
# entries (key `bot:{bot_id}`) have a TTL (1800s active / 21600s
# inactive) and expire on their own. The next reconcile loop (every
# 300s) will rebuild the in-memory active_bots map from Cassandra, so
# deleted bots disappear from the trading engine within ~5 minutes
# regardless.
