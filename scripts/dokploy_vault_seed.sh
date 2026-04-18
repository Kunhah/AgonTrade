#!/usr/bin/env bash
set -euo pipefail

# Dokploy startup-safe admin seeding script (idempotent).
# Runs against Postgres in Docker via psql and create-or-update by email.
#
# Required env vars:
#   POSTGRES_CONTAINER_NAME=<dokploy postgres container name>
#   PASSWORD_PEPPER=...
#   VAULT_73194_EMAIL / VAULT_73194_PASSWORD
#   VAULT_84217_EMAIL / VAULT_84217_PASSWORD
#
# Optional:
#   POSTGRES_DB=epochalquant
#   POSTGRES_USER=postgres

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/lib/docker_bootstrap.sh"
HASHER_MANIFEST="${SCRIPT_DIR}/../EpochalQuant_Frontend/backend/Cargo.toml"

require_cmd docker
require_cmd cargo
ensure_docker_running

: "${POSTGRES_CONTAINER_NAME:?POSTGRES_CONTAINER_NAME is required}"
: "${PASSWORD_PEPPER:?PASSWORD_PEPPER must be exported before running this script}"
POSTGRES_DB="${POSTGRES_DB:-epochalquant}"
POSTGRES_USER="${POSTGRES_USER:-postgres}"

normalize_username() {
  local email="$1"
  local local_part="${email%%@*}"
  echo "${local_part}" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9._-'
}

argon2_hash() {
  local plain="$1"
  cargo run --quiet --manifest-path "${HASHER_MANIFEST}" --bin password_hash -- "${plain}"
}

psql_exec() {
  local sql="$1"
  docker exec -i "${POSTGRES_CONTAINER_NAME}" psql -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -v ON_ERROR_STOP=1 -c "${sql}"
}

upsert_one() {
  local email="$1"
  local username="$2"
  local password_plain="$3"

  if [[ -z "${email}" || -z "${password_plain}" ]]; then
    echo "Skipping entry with empty email/password."
    return 0
  fi

  local password_hash
  password_hash="$(argon2_hash "${password_plain}")"

  echo "Creating/updating seeded account ${email}"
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
}

EMAIL_1="${VAULT_73194_EMAIL:-}"
PASSWORD_1="${VAULT_73194_PASSWORD:-}"
USERNAME_1="${VAULT_73194_USERNAME:-}"
if [[ -n "${EMAIL_1}" && -z "${USERNAME_1}" ]]; then
  USERNAME_1="$(normalize_username "${EMAIL_1}")"
fi

EMAIL_2="${VAULT_84217_EMAIL:-}"
PASSWORD_2="${VAULT_84217_PASSWORD:-}"
USERNAME_2="${VAULT_84217_USERNAME:-}"
if [[ -n "${EMAIL_2}" && -z "${USERNAME_2}" ]]; then
  USERNAME_2="$(normalize_username "${EMAIL_2}")"
fi

if [[ -z "${EMAIL_1}" || -z "${PASSWORD_1}" || -z "${EMAIL_2}" || -z "${PASSWORD_2}" ]]; then
  echo "Missing required VAULT seed env vars."
  echo "Required:"
  echo "  VAULT_73194_EMAIL / VAULT_73194_PASSWORD"
  echo "  VAULT_84217_EMAIL / VAULT_84217_PASSWORD"
  exit 1
fi

psql_exec "CREATE EXTENSION IF NOT EXISTS pgcrypto;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS roles TEXT[] NOT NULL DEFAULT ARRAY['10001']::TEXT[];"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN NOT NULL DEFAULT FALSE;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS confirmation_token TEXT;"
psql_exec "ALTER TABLE users ADD COLUMN IF NOT EXISTS two_factor_enabled BOOLEAN NOT NULL DEFAULT FALSE;"

upsert_one "${EMAIL_1,,}" "${USERNAME_1}" "${PASSWORD_1}"
upsert_one "${EMAIL_2,,}" "${USERNAME_2}" "${PASSWORD_2}"

echo "Vault seed complete."
