#!/usr/bin/env bash
# Force a Valkey RDB save and copy the dump off the volume.
#
# AOF (appendonly) is already enabled in the compose, which is what
# protects you from a crash. RDB snapshots are for *off-host* archival —
# you can ship the .rdb file to S3/Backblaze/etc. and restore on a fresh
# Valkey instance later.
#
# Run from cron, e.g.:
#   30 3 * * * /opt/EpochalQuant/scripts/valkey_backup.sh >>/var/log/valkey_backup.log 2>&1
#
# Env:
#   VALKEY_CONTAINER  default valkey
#   BACKUP_ROOT       default /var/backups/valkey
#   RETAIN_DAYS       default 7

set -euo pipefail

CONTAINER="${VALKEY_CONTAINER:-valkey}"
BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/valkey}"
RETAIN_DAYS="${RETAIN_DAYS:-7}"

TAG="$(date -u +%Y%m%dT%H%M%SZ)"

if ! docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null | grep -q true; then
  echo "[valkey_backup] container ${CONTAINER} is not running" >&2
  exit 1
fi

echo "[valkey_backup] triggering BGSAVE"
docker exec "$CONTAINER" valkey-cli BGSAVE

# Wait for the background save to finish (LASTSAVE returns a unix ts).
before="$(docker exec "$CONTAINER" valkey-cli LASTSAVE)"
deadline=$((SECONDS + 120))
while (( SECONDS < deadline )); do
  now="$(docker exec "$CONTAINER" valkey-cli LASTSAVE)"
  if [[ "$now" != "$before" ]]; then
    break
  fi
  sleep 2
done

mkdir -p "$BACKUP_ROOT"
docker cp "${CONTAINER}:/data/dump.rdb" "${BACKUP_ROOT}/dump-${TAG}.rdb"

# Prune old.
find "$BACKUP_ROOT" -maxdepth 1 -name 'dump-*.rdb' -type f -mtime "+${RETAIN_DAYS}" -print -delete

echo "[valkey_backup] saved ${BACKUP_ROOT}/dump-${TAG}.rdb"
