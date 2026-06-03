# Postgres TLS (DATABASE_SSLMODE=verify-full)

Enables encrypted, certificate-verified Postgres connections. Verified locally:
`verify-full` with the right CA connects; with a wrong CA it is rejected
(`certificate verify failed`).

The backends already support it (`apply_ssl` in the bot `database/mod.rs` and the
frontend `shared/postgres.rs`): set `DATABASE_SSLMODE` + `DATABASE_SSL_ROOT_CERT`.

## 1. Generate certs (on the host that runs Postgres)

The server cert's SAN **must** include the hostname the backends connect to —
`postgres` for the in-compose service. Keep the keys private (never commit).

```bash
mkdir -p pgcerts && cd pgcerts
# Self-signed CA
openssl req -new -x509 -nodes -newkey rsa:2048 -keyout ca.key -out ca.crt -days 3650 \
  -subj "/CN=EpochalQuant-CA" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
# Server key + CSR
openssl req -new -nodes -newkey rsa:2048 -keyout server.key -out server.csr -subj "/CN=postgres"
# Sign with SAN (rustls/verify-full matches SAN, not CN)
printf 'basicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=DNS:postgres,DNS:localhost,IP:127.0.0.1\n' > server.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 3650 -extfile server.ext
chmod 600 server.key && rm -f server.csr server.ext ca.srl
```

## 2. Enable TLS on the Postgres service

Wrap the entrypoint so the cert/key land with postgres-owned `0600`/`0644`
perms (the image rejects mounted host-owned keys), without rewriting the base
`command`'s tuning flags. Add to the `postgres` service:

```yaml
    user: root
    entrypoint:
      - /bin/bash
      - -c
      - |
        install -o postgres -g postgres -m 600 /pgcerts/server.key /var/lib/postgresql/server.key
        install -o postgres -g postgres -m 644 /pgcerts/server.crt /var/lib/postgresql/server.crt
        exec /usr/local/bin/docker-entrypoint.sh "$@" \
          -c ssl=on \
          -c ssl_cert_file=/var/lib/postgresql/server.crt \
          -c ssl_key_file=/var/lib/postgresql/server.key
      - _
    volumes:
      - ./pgcerts/server.crt:/pgcerts/server.crt:ro
      - ./pgcerts/server.key:/pgcerts/server.key:ro
```

(`"$@"` is the original `command` array — all tuning flags are preserved.)

## 3. Point the backends at it

On the `backend` and `frontend` services:

```yaml
    environment:
      - DATABASE_SSLMODE=verify-full
      - DATABASE_SSL_ROOT_CERT=/pgcerts/ca.crt
    volumes:
      - ./pgcerts/ca.crt:/pgcerts/ca.crt:ro
```

In dokploy, set the two env vars in the service env UI and mount the CA file.

## 4. Verify

```bash
# SSL is on
docker exec <pg> psql "$URL" -tAc "SHOW ssl;"            # -> on
# All app connections encrypted
docker exec <pg> psql "$URL" -tAc \
  "SELECT count(*) FILTER (WHERE ssl), count(*) FROM pg_stat_ssl JOIN pg_stat_activity USING(pid) WHERE application_name LIKE 'epochalquant%';"
# Verification is real: wrong CA must fail
psql "host=postgres sslmode=verify-full sslrootcert=/wrong.crt ..."   # -> certificate verify failed
```

## Notes
- Self-signed is fine for an internal Postgres. For a managed DB with a
  publicly-trusted cert, set `DATABASE_SSLMODE=verify-full` and **leave
  `DATABASE_SSL_ROOT_CERT` empty** (system root store). For AWS RDS etc., use
  the provider CA bundle.
- The bot `backend` image must be rebuilt to include `apply_ssl` before it
  honors these env vars; until then it connects with sqlx's default (still
  TLS-encrypted when the server offers it, just unverified).
- Rotate the server cert before `-days 3650`; the CA can be longer-lived.
