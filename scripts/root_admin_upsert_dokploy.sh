#!/usr/bin/env bash
set -euo pipefail

# Root-only admin upsert for Dokploy Postgres container.
# Requires:
# - root shell
# - docker CLI
# - cargo on host
# - PASSWORD_PEPPER exported in the environment

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/lib/docker_bootstrap.sh"
HASHER_MANIFEST="${SCRIPT_DIR}/../EpochalQuant_Frontend/backend/Cargo.toml"

if [[ "${EUID}" -ne 0 ]]; then
  echo "This script must be run as root."
  exit 1
fi

OP_PASS_FILE="/root/.epochal_admin_op_password"
if [[ ! -f "${OP_PASS_FILE}" ]]; then
  echo "Missing ${OP_PASS_FILE}"
  echo "Create it once with a strong secret:"
  echo "  echo 'YOUR_OPERATION_PASSWORD' > ${OP_PASS_FILE}"
  echo "  chmod 600 ${OP_PASS_FILE}"
  exit 1
fi

read -r -s -p "Operation password: " OP_PASS_INPUT
echo
OP_PASS_EXPECTED="$(cat "${OP_PASS_FILE}")"
if [[ "${OP_PASS_INPUT}" != "${OP_PASS_EXPECTED}" ]]; then
  echo "Invalid operation password."
  exit 1
fi

if [[ "${1:-}" == "" ]]; then
  echo "Usage: $0 <postgres_container_name> [database] [user]"
  echo "Example: $0 dokploy-postgres epochalquant postgres"
  exit 2
fi

POSTGRES_CONTAINER="$1"
DATABASE_NAME="${2:-epochalquant}"
DATABASE_USER="${3:-postgres}"

EMAILS=(
  "cunhadeoliveirap@yahoo.com.br"
  "pedrocunhadeoliveirax@gmail.com"
)
USERNAMES=(
  "cunhadeoliveirap"
  "pedrocunhadeoliveirax"
)

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

require_cmd docker
require_cmd cargo
ensure_docker_running

: "${PASSWORD_PEPPER:?PASSWORD_PEPPER must be exported before running this script}"

psql_exec() {
  local sql="$1"
  docker exec -i "${POSTGRES_CONTAINER}" psql -U "${DATABASE_USER}" -d "${DATABASE_NAME}" -v ON_ERROR_STOP=1 -c "${sql}"
}

argon2_hash() {
  local plain="$1"
  cargo run --quiet --manifest-path "${HASHER_MANIFEST}" --bin password_hash -- "${plain}"
}

echo "Using Postgres container: ${POSTGRES_CONTAINER}"
echo "Using database: ${DATABASE_NAME}"

psql_exec "CREATE EXTENSION IF NOT EXISTS pgcrypto;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS roles TEXT[] NOT NULL DEFAULT ARRAY['10001']::TEXT[];"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN NOT NULL DEFAULT FALSE;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS confirmation_token TEXT;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS two_factor_enabled BOOLEAN NOT NULL DEFAULT FALSE;"

for idx in 0 1; do
  email="${EMAILS[$idx]}"
  username="${USERNAMES[$idx]}"

  read -r -s -p "Set app password for ${email}: " plain_password
  echo
  if [[ -z "${plain_password}" ]]; then
    echo "Password cannot be empty for ${email}"
    exit 1
  fi

  password_hash="$(argon2_hash "${plain_password}")"

  psql_exec "
INSERT INTO users (
  id, username, email, password_hash, tier, roles, is_active, email_verified,
  confirmation_token, two_factor_enabled, created_at, updated_at
) VALUES (
  gen_random_uuid(), '${username}', '${email}', '${password_hash}', 0,
  ARRAY['10001','941732879']::TEXT[], TRUE, TRUE,
  NULL, FALSE, NOW(), NOW()
)
ON CONFLICT (email) DO UPDATE
SET username = EXCLUDED.username,
    password_hash = EXCLUDED.password_hash,
    tier = EXCLUDED.tier,
    roles = EXCLUDED.roles,
    is_active = EXCLUDED.is_active,
    email_verified = EXCLUDED.email_verified,
    confirmation_token = EXCLUDED.confirmation_token,
    two_factor_enabled = EXCLUDED.two_factor_enabled,
    updated_at = NOW();
"
done

echo "Done. Admin upsert completed for both accounts."
