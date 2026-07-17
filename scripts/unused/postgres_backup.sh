#!/usr/bin/env bash
# pg_dump the EpochalQuant database to a gzipped file and prune old
# dumps. Postgres is the system-of-record for auth/billing — losing it
# is much worse than losing Cassandra rows or Valkey cache, so this is
# the most important backup of the three.
#
# Run from cron, e.g.:
#   0 4 * * * /opt/EpochalQuant/scripts/postgres_backup.sh >>/var/log/postgres_backup.log 2>&1
#
# Env:
#   POSTGRES_CONTAINER  default postgres (or whatever Dokploy named it)
#   POSTGRES_USER       default postgres
#   POSTGRES_DB         default epochalquant
#   BACKUP_ROOT         default /var/backups/postgres
#   RETAIN_DAYS         default 14

set -euo pipefail

CONTAINER="${POSTGRES_CONTAINER:-postgres}"
USER_NAME="${POSTGRES_USER:-postgres}"
DB_NAME="${POSTGRES_DB:-epochalquant}"
BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/postgres}"
RETAIN_DAYS="${RETAIN_DAYS:-14}"

TAG="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="${BACKUP_ROOT}/${DB_NAME}-${TAG}.sql.gz"

if ! docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null | grep -q true; then
  echo "[postgres_backup] container ${CONTAINER} is not running" >&2
  exit 1
fi

mkdir -p "$BACKUP_ROOT"

echo "[postgres_backup] dumping ${DB_NAME} from ${CONTAINER}"
docker exec "$CONTAINER" pg_dump -U "$USER_NAME" -d "$DB_NAME" --no-owner --no-privileges \
  | gzip -9 > "$OUT"

# Sanity check: empty dump = something broke.
if [[ ! -s "$OUT" ]]; then
  echo "[postgres_backup] dump produced no output" >&2
  rm -f "$OUT"
  exit 1
fi

find "$BACKUP_ROOT" -maxdepth 1 -name "${DB_NAME}-*.sql.gz" -type f -mtime "+${RETAIN_DAYS}" -print -delete

echo "[postgres_backup] saved ${OUT} ($(du -h "$OUT" | awk '{print $1}'))"
