#!/usr/bin/env bash
# Take a Cassandra snapshot, copy it out of the container into a host
# directory, and prune snapshots older than RETAIN_DAYS.
#
# Snapshots are hard links — they're cheap until SSTables get rewritten,
# at which point the snapshot keeps the old files alive. Don't keep them
# forever; copy them off-VPS (object storage) on a schedule and then
# clear them from the source.
#
# Run from cron, e.g.:
#   0 3 * * * /opt/EpochalQuant/scripts/cassandra_snapshot.sh >>/var/log/cassandra_snapshot.log 2>&1
#
# Env (all optional):
#   CASSANDRA_CONTAINER  default cassandra
#   KEYSPACE             default epochalquant (use "" to snapshot all)
#   BACKUP_ROOT          default /var/backups/cassandra
#   RETAIN_DAYS          default 7

set -euo pipefail

CONTAINER="${CASSANDRA_CONTAINER:-cassandra}"
KEYSPACE="${KEYSPACE:-epochalquant}"
BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/cassandra}"
RETAIN_DAYS="${RETAIN_DAYS:-7}"

TAG="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${BACKUP_ROOT}/${TAG}"

if ! docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null | grep -q true; then
  echo "[cassandra_snapshot] container ${CONTAINER} is not running" >&2
  exit 1
fi

echo "[cassandra_snapshot] taking snapshot tag=${TAG} keyspace=${KEYSPACE:-<all>}"
if [[ -n "$KEYSPACE" ]]; then
  docker exec "$CONTAINER" nodetool snapshot -t "$TAG" "$KEYSPACE"
else
  docker exec "$CONTAINER" nodetool snapshot -t "$TAG"
fi

mkdir -p "$DEST"

# Copy every snapshots/<TAG> directory under /var/lib/cassandra/data out
# of the container, preserving keyspace/table layout.
docker exec "$CONTAINER" sh -c "cd /var/lib/cassandra/data && find . -type d -name '${TAG}' -path '*/snapshots/${TAG}'" \
  | while read -r path; do
      rel="${path#./}"
      mkdir -p "${DEST}/${rel%/*}"
      docker cp "${CONTAINER}:/var/lib/cassandra/data/${rel}/." "${DEST}/${rel}/"
    done

echo "[cassandra_snapshot] copied to ${DEST}"

# Clear the in-container snapshot now that we've copied it out — keeps
# disk usage in check inside the Cassandra data volume.
docker exec "$CONTAINER" nodetool clearsnapshot -t "$TAG" || true

# Prune old host backups.
find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -mtime "+${RETAIN_DAYS}" -print -exec rm -rf {} +

echo "[cassandra_snapshot] done. retained ${RETAIN_DAYS} days under ${BACKUP_ROOT}"
