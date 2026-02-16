#!/usr/bin/env bash
set -euo pipefail

# Root-only admin upsert for Dokploy Cassandra container.
# Requires:
# - root shell
# - docker CLI
# - python3 with bcrypt module on host (pip install bcrypt)
# - cqlsh available inside Cassandra container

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
  echo "Usage: $0 <cassandra_container_name> [keyspace]"
  echo "Example: $0 dokploy-cassandra epochalquant"
  exit 2
fi

CASS_CONTAINER="$1"
KEYSPACE="${2:-epochalquant}"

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
require_cmd python3

python3 - <<'PY' >/dev/null 2>&1
import bcrypt
print("ok")
PY

container_exec_cql() {
  local query="$1"
  docker exec -i "${CASS_CONTAINER}" cqlsh -e "${query}"
}

bcrypt_hash() {
  local plain="$1"
  python3 - "$plain" <<'PY'
import sys, bcrypt
pw = sys.argv[1].encode("utf-8")
print(bcrypt.hashpw(pw, bcrypt.gensalt(rounds=12)).decode("utf-8"))
PY
}

extract_uuid() {
  grep -Eo '[0-9a-fA-F-]{36}' | head -n1 || true
}

echo "Using Cassandra container: ${CASS_CONTAINER}"
echo "Using keyspace: ${KEYSPACE}"

for idx in 0 1; do
  email="${EMAILS[$idx]}"
  username="${USERNAMES[$idx]}"

  read -r -s -p "Set app password for ${email}: " plain_password
  echo
  if [[ -z "${plain_password}" ]]; then
    echo "Password cannot be empty for ${email}"
    exit 1
  fi

  password_hash="$(bcrypt_hash "${plain_password}")"

  existing_user_id="$(
    container_exec_cql "SELECT user_id FROM ${KEYSPACE}.users_by_email WHERE email='${email}';" | extract_uuid
  )"
  if [[ -z "${existing_user_id}" ]]; then
    user_id="$(uuidgen | tr 'A-Z' 'a-z')"
    echo "Creating admin user ${email} with user_id ${user_id}"
  else
    user_id="${existing_user_id}"
    echo "Updating existing user ${email} (user_id ${user_id})"
  fi

  container_exec_cql "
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
done

echo "Done. Admin upsert completed for both accounts."
