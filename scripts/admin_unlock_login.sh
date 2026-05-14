#!/usr/bin/env bash
# Reset the IP / machine-fingerprint security lock for an admin user.
#
# Use case: an admin lost access because their IP or device fingerprint
# changed and the dual-control approval workflow can't be completed (only one
# admin in the project, lost backup device, etc.). Run this script over SSH
# on the host to clear the lock so the next login from a fresh device works
# without an approval challenge from another admin.
#
# What it does:
#   - Looks up the user by email OR username (one of EMAIL / USERNAME envs).
#   - Verifies the user is an admin (roles array contains '941732879').
#   - Clears users.last_login_ip and users.last_machine_fingerprint.
#   - Deletes any pending/approved admin_login_approval_requests for that user.
#
# What it does NOT do:
#   - Reset password (use root_admin_upsert_dokploy.sh for that).
#   - Disable 2FA (the user must still pass email/TOTP 2FA on the next login).
#   - Bypass any rate limiting (those reset on their own timer).
#
# Requires:
#   - Run on the host with `docker` available (script execs into the Postgres
#     container). For non-Docker installs, set RAW_PSQL=1 and provide a
#     PSQL_URL env var pointing at the database directly.
#   - Operation password file at /root/.epochal_admin_op_password (matches the
#     other privileged scripts in this directory).
#
# Usage:
#   sudo EMAIL=admin@example.com   ./admin_unlock_login.sh <postgres_container>
#   sudo USERNAME=admin_user       ./admin_unlock_login.sh <postgres_container>
#   sudo RAW_PSQL=1 PSQL_URL=postgres://... USERNAME=admin_user ./admin_unlock_login.sh
#
# Optional positional args (when using docker mode):
#   $1 postgres container name (e.g. dokploy-postgres)
#   $2 database name           (default: epochalquant)
#   $3 database user           (default: postgres)
set -euo pipefail

OP_PASS_FILE="/root/.epochal_admin_op_password"

if [[ "${EUID}" -ne 0 ]] && [[ "${RAW_PSQL:-0}" != "1" ]]; then
  echo "This script must be run as root (or set RAW_PSQL=1 to use PSQL_URL directly)." >&2
  exit 1
fi

if [[ -f "${OP_PASS_FILE}" ]]; then
  read -r -s -p "Operation password: " OP_PASS_INPUT
  echo
  OP_PASS_EXPECTED="$(cat "${OP_PASS_FILE}")"
  if [[ "${OP_PASS_INPUT}" != "${OP_PASS_EXPECTED}" ]]; then
    echo "Invalid operation password." >&2
    exit 1
  fi
else
  echo "WARNING: ${OP_PASS_FILE} not found. Skipping op-password check." >&2
  echo "         Create it with a strong secret if you want this gate enforced:" >&2
  echo "           echo 'YOUR_OPERATION_PASSWORD' > ${OP_PASS_FILE}" >&2
  echo "           chmod 600 ${OP_PASS_FILE}" >&2
fi

EMAIL="${EMAIL:-}"
USERNAME="${USERNAME:-}"
if [[ -z "${EMAIL}" && -z "${USERNAME}" ]]; then
  echo "Set EMAIL=... or USERNAME=... in the environment to identify the admin." >&2
  exit 2
fi

# Build a single sqlx-friendly WHERE predicate. Both columns are indexed.
if [[ -n "${EMAIL}" ]]; then
  PREDICATE="email = '$(printf '%s' "${EMAIL}" | sed "s/'/''/g")'"
  WHO="email=${EMAIL}"
else
  PREDICATE="username = '$(printf '%s' "${USERNAME}" | sed "s/'/''/g")'"
  WHO="username=${USERNAME}"
fi

# 941732879 is the admin role marker (see is_admin_identity in auth.rs). The
# guard prevents this script from accidentally clearing the lock on a regular
# user account, which would weaken the security posture without solving the
# problem the script exists for.
ADMIN_ROLE_GUARD="AND '941732879' = ANY(roles)"

run_psql() {
  local sql="$1"
  if [[ "${RAW_PSQL:-0}" == "1" ]]; then
    : "${PSQL_URL:?Set PSQL_URL when RAW_PSQL=1}"
    psql "${PSQL_URL}" -v ON_ERROR_STOP=1 -X -c "${sql}"
  else
    if [[ -z "${POSTGRES_CONTAINER:-}" ]]; then
      echo "Pass the postgres container name as the first argument (e.g. dokploy-postgres)." >&2
      exit 2
    fi
    docker exec -i "${POSTGRES_CONTAINER}" \
      psql -U "${DATABASE_USER}" -d "${DATABASE_NAME}" -v ON_ERROR_STOP=1 -X -c "${sql}"
  fi
}

if [[ "${RAW_PSQL:-0}" != "1" ]]; then
  if [[ "${1:-}" == "" ]]; then
    echo "Usage: sudo EMAIL=... $0 <postgres_container> [database] [user]" >&2
    echo "       sudo USERNAME=... $0 <postgres_container> [database] [user]" >&2
    exit 2
  fi
  POSTGRES_CONTAINER="$1"
  DATABASE_NAME="${2:-epochalquant}"
  DATABASE_USER="${3:-postgres}"
  echo "Using Postgres container: ${POSTGRES_CONTAINER}"
  echo "Using database: ${DATABASE_NAME}"
fi

echo "Target admin: ${WHO}"

# 1. Confirm the user exists and is actually an admin before touching anything.
MATCH_OUTPUT="$(run_psql "SELECT id, username, email FROM users WHERE ${PREDICATE} ${ADMIN_ROLE_GUARD};" 2>&1 || true)"
echo "${MATCH_OUTPUT}"
if ! echo "${MATCH_OUTPUT}" | grep -Eq '\([1-9][0-9]* row'; then
  echo "No admin user matched ${WHO}. Refusing to clear locks for non-admin accounts." >&2
  exit 3
fi

# 2. Clear the IP / fingerprint lock and bump updated_at so audit logs reflect
#    the change. enforce_admin_login_approval only fires when BOTH ip and
#    fingerprint differ from the stored values, so resetting either column
#    alone would still trip the lock — clear both.
run_psql "UPDATE users SET last_login_ip = NULL, last_machine_fingerprint = NULL, updated_at = NOW() WHERE ${PREDICATE} ${ADMIN_ROLE_GUARD};"

# 3. Delete any pending or already-approved approval requests targeting this
#    admin so the next login starts from a clean slate. Using DELETE rather
#    than UPDATE ... status='consumed' so the rows don't keep showing up in
#    list_pending_admin_login_approvals afterwards.
run_psql "DELETE FROM admin_login_approval_requests WHERE target_admin_id IN (SELECT id FROM users WHERE ${PREDICATE} ${ADMIN_ROLE_GUARD});"

cat <<EOF

Done. The admin's IP / fingerprint lock is cleared and pending approval
requests have been deleted. The next login still has to pass any email/TOTP
2FA the account has enabled, but it will no longer require a second admin's
approval over email.

If the user still gets blocked, double-check:
  - The PASSWORD/2FA secrets they're using match what is stored.
  - SMTP is healthy (an email 2FA code may need to be re-sent).
  - The frontend is hitting the right backend (auth.rs reads the same DB
    these queries just modified).
EOF
