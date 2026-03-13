#!/usr/bin/env bash
set -euo pipefail

# Dokploy startup-safe admin seeding script (idempotent).
# Runs against Cassandra in Docker via cqlsh and create-or-update by email.
#
# Required env vars (example mapping):
#   VAULT_73194_EMAIL=cunhadeoliveirap@yahoo.com.br
#   VAULT_73194_PASSWORD=...
#   VAULT_73194_USERNAME=cunhadeoliveirap   # optional; defaults from email local-part
#
#   VAULT_84217_EMAIL=pedrocunhadeoliveirax@gmail.com
#   VAULT_84217_PASSWORD=...
#   VAULT_84217_USERNAME=pedrocunhadeoliveirax  # optional
#
# Also required:
#   CASSANDRA_CONTAINER_NAME=<dokploy cassandra container name>
# Optional:
#   CASSANDRA_KEYSPACE=epochalquant

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1"
    exit 1
  }
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HASHER_MANIFEST="${SCRIPT_DIR}/../EpochalQuant_Frontend/backend/Cargo.toml"

require_cmd docker
require_cmd cargo
require_cmd uuidgen

: "${CASSANDRA_CONTAINER_NAME:?CASSANDRA_CONTAINER_NAME is required}"
: "${PASSWORD_PEPPER:?PASSWORD_PEPPER must be exported before running this script}"
KEYSPACE="${CASSANDRA_KEYSPACE:-epochalquant}"

normalize_username() {
  local email="$1"
  local local_part="${email%%@*}"
  echo "${local_part}" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9._-'
}

argon2_hash() {
  local plain="$1"
  cargo run --quiet --manifest-path "${HASHER_MANIFEST}" --bin password_hash -- "${plain}"
}

cql() {
  local query="$1"
  docker exec -i "${CASSANDRA_CONTAINER_NAME}" cqlsh -e "${query}"
}

extract_uuid() {
  grep -Eo '[0-9a-fA-F-]{36}' | head -n1 || true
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

  local existing_user_id
  existing_user_id="$(
    cql "SELECT user_id FROM ${KEYSPACE}.users_by_email WHERE email='${email}';" | extract_uuid
  )"

  local user_id
  if [[ -z "${existing_user_id}" ]]; then
    user_id="$(uuidgen | tr 'A-Z' 'a-z')"
    echo "Creating/updating seeded account ${email} (${user_id})"
  else
    user_id="${existing_user_id}"
    echo "Updating seeded account ${email} (${user_id})"
  fi

  cql "
INSERT INTO ${KEYSPACE}.users_by_email (email, user_id) VALUES ('${email}', ${user_id});
INSERT INTO ${KEYSPACE}.users_by_username (username, user_id) VALUES ('${username}', ${user_id});
UPDATE ${KEYSPACE}.users
SET username='${username}',
    email='${email}',
    password_hash='${password_hash}',
    tier='Free',
    roles={'10001','941732879'},
    is_active=true,
    email_verified=true,
    confirmation_token=null,
    two_factor_enabled=false,
    updated_at=toTimestamp(now())
WHERE user_id=${user_id};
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

upsert_one "${EMAIL_1,,}" "${USERNAME_1}" "${PASSWORD_1}"
upsert_one "${EMAIL_2,,}" "${USERNAME_2}" "${PASSWORD_2}"

echo "Vault seed complete."
