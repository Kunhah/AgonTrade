# Dokploy wiring guide

Step-by-step setup for the eight Dokploy applications described in
[BLUE_GREEN.md](./BLUE_GREEN.md). Every value you need to paste is in the
matching template under [`env/`](./env/) — find it, replace `REPLACE_*`
and `PASTE_FROM_SHARED_ENV` placeholders with real values, then paste
into the Dokploy app's env panel.

## Generate the shared secrets ONCE (do this first)

These are reused across the four app stacks (frontend-blue/green,
backend-blue/green). Generate them locally, then paste into each app:

```bash
# JWT keys (Ed25519). The compose expects PEM format.
openssl genpkey -algorithm ed25519 -out jwt-private.pem
openssl pkey   -in  jwt-private.pem -pubout -out jwt-public.pem
cat jwt-private.pem   # → JWT_ACCESS_SECRET (multi-line OK in Dokploy)
cat jwt-public.pem    # → JWT_PUBLIC_SECRET

# Master encryption key (32 bytes, base64).
openssl rand -base64 32   # → MASTER_ENCRYPTION_KEY

# Password pepper (random secret).
openssl rand -hex 32      # → PASSWORD_PEPPER

# Internal sync secret (frontend ↔ backend internal API auth).
openssl rand -hex 24      # → INTERNAL_SYNC_SECRET
```

Save those five values somewhere safe (1Password / Bitwarden / a private
note). You'll paste them into FOUR Dokploy apps later: both backends,
both frontends. They MUST be byte-identical across the four apps or
JWTs/cookies issued by one won't be accepted by the other.

## Order of deployment (8 apps)

The apps are listed in dependency order. Deploy them top to bottom.

### 1. eq-postgres (Dokploy database preset)

In Dokploy: **Databases → New Postgres**.
- Name: `eq-postgres`
- Database name: `epochalquant`
- User: `postgres` (default)
- Password: set a strong one
- Network: `dokploy-network`

After it shows healthy, open it and copy the **Internal Connection URL**
shown in the database panel. It looks like:

```
postgresql://postgres:<password>@eq-postgres-db-<id>:5432/epochalquant
```

This is your `POSTGRES_DATABASE_URL`. Save it — you'll paste it into
four other apps.

### 2. eq-cassandra (Compose app)

- New **Compose** application named `eq-cassandra`.
- Compose source: paste the contents of [`cassandra.compose.yml`](./cassandra.compose.yml).
- Env: paste from [`env/eq-cassandra.env`](./env/eq-cassandra.env). No secrets here.
- Deploy. Wait for healthcheck (can take 2–4 minutes; Cassandra is slow to boot).

### 3. eq-valkey (Compose app)

- New **Compose** application named `eq-valkey`.
- Compose source: [`valkey.compose.yml`](./valkey.compose.yml).
- Env: [`env/eq-valkey.env`](./env/eq-valkey.env).
- Deploy.

### 4. eq-agent (Compose app)

- New **Compose** application named `eq-agent`.
- Compose source: [`agent.compose.yml`](./agent.compose.yml).
- Env: [`env/eq-agent.env`](./env/eq-agent.env). Set `GROQ_API_KEY`.
- Deploy.

### 5. eq-backend-blue (Compose app — first app stack)

- New **Compose** application named `eq-backend-blue`.
- Compose source: [`backend.compose.yml`](./backend.compose.yml).
- Env: paste from [`env/eq-backend-blue.env`](./env/eq-backend-blue.env). Replace:
  - `JWT_ACCESS_SECRET`, `JWT_PUBLIC_SECRET` — from your generated keys
  - `MASTER_ENCRYPTION_KEY`, `PASSWORD_PEPPER`, `INTERNAL_SYNC_SECRET`
  - `POSTGRES_DATABASE_URL` — from step 1
  - `TELOXIDE_TOKEN` — from BotFather
  - `RESEND_API_KEY` — from Resend dashboard
- Deploy. Wait for healthcheck. Verify in logs that you see:
  ```
  postgres connect attempt 1/40 url=postgresql://postgres:****@...
  postgres connected on attempt 1 ...
  ```

### 6. eq-backend-green (Compose app)

- New **Compose** application named `eq-backend-green`.
- Compose source: **same file** as blue ([`backend.compose.yml`](./backend.compose.yml)).
  *(Yes — both colors point at the same compose file. Only env differs.)*
- Env: paste from [`env/eq-backend-green.env`](./env/eq-backend-green.env). Same shared
  secrets as blue. Note `STACK_COLOR=green`, `TRAEFIK_ENABLE=false`,
  empty `COMPOSE_PROFILES`, and small CPU/MEM limits.
- Deploy. It will boot at minimal capacity, idle, not receiving traffic.

### 7. eq-frontend-blue (Compose app)

- New **Compose** application named `eq-frontend-blue`.
- Compose source: [`frontend.compose.yml`](./frontend.compose.yml).
- Env: paste from [`env/eq-frontend-blue.env`](./env/eq-frontend-blue.env). The four
  shared secrets (`JWT_*`, `MASTER_ENCRYPTION_KEY`, `PASSWORD_PEPPER`,
  `INTERNAL_SYNC_SECRET`, `POSTGRES_DATABASE_URL`) MUST be identical to
  what you set on `eq-backend-blue`. Plus:
  - `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` — from Stripe dashboard
  - `STRIPE_PRICE_*_MONTHLY/YEARLY` — from Stripe Products page
  - `STRIPE_PRODUCT_*` — parent product IDs (used by tier-restricted coupons)
- Deploy.

### 8. eq-frontend-green (Compose app)

- New **Compose** application named `eq-frontend-green`.
- Same compose file as blue ([`frontend.compose.yml`](./frontend.compose.yml)).
- Env: paste from [`env/eq-frontend-green.env`](./env/eq-frontend-green.env). Same
  shared secrets, same Stripe IDs. Note `STACK_COLOR=green`,
  `TRAEFIK_ENABLE=false`, idle CPU/MEM limits.
- Deploy. Idle.

## DNS

Point Hostinger DNS at your VPS IP. You need three records:

| Type | Name | Value | Why |
|---|---|---|---|
| A | `@` | `<VPS IP>` | Apex domain `epochalquant.cloud` |
| CNAME | `www` | `epochalquant.cloud` | `www.epochalquant.cloud` |
| A | `api` | `<VPS IP>` | `api.epochalquant.cloud` (backend) |

Wait for propagation (usually a few minutes; check with `dig epochalquant.cloud`).

## First sanity check

Open `https://epochalquant.cloud`. You should hit `eq-frontend-blue`,
which calls `backend-blue` over `dokploy-network`. Stripe-driven pages
should work; the `/api/payment/*` endpoints will return 200 instead of
503.

## What lives where (env-var routing summary)

This map shows which env var goes into which Dokploy app, in case you
want to verify your work:

| Var | postgres | cassandra | valkey | agent | backend-blue | backend-green | frontend-blue | frontend-green |
|---|---|---|---|---|---|---|---|---|
| `STACK_COLOR` | — | — | — | — | blue | green | blue | green |
| `TRAEFIK_ENABLE` | — | — | — | — | true | false | true | false |
| `COMPOSE_PROFILES` | — | — | — | — | telegram | (empty) | — | — |
| `JWT_ACCESS_SECRET` | — | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `JWT_PUBLIC_SECRET` | — | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `MASTER_ENCRYPTION_KEY` | — | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `PASSWORD_PEPPER` | — | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `INTERNAL_SYNC_SECRET` | — | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `POSTGRES_DATABASE_URL` | (it IS this) | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `TELOXIDE_TOKEN` | — | — | — | — | ✓ (live) | (when active) | — | — |
| `STRIPE_SECRET_KEY` | — | — | — | — | — | — | ✓ | ✓ |
| `STRIPE_WEBHOOK_SECRET` | — | — | — | — | — | — | ✓ | ✓ |
| `STRIPE_PRICE_*` | — | — | — | — | — | — | ✓ | ✓ |
| `STRIPE_PRODUCT_*` | — | — | — | — | — | — | ✓ | ✓ |
| `RESEND_API_KEY` | — | — | — | — | ✓ | ✓ | ✓ | ✓ |
| `GROQ_API_KEY` | — | — | — | ✓ | — | — | — | — |
| `BACKEND_APP_DOMAIN` | — | — | — | — | api... | api... | — | — |
| `FRONTEND_APP_DOMAIN` | — | — | — | — | — | — | epochalquant.cloud | epochalquant.cloud |
| `*_CPU_LIMIT` / `*_MEM_LIMIT` | — | — | — | — | prod | idle | prod | idle |

## Stripe webhook URL (after first deploy)

Add a webhook in [Stripe Dashboard → Webhooks](https://dashboard.stripe.com/webhooks):

- Endpoint URL: `https://epochalquant.cloud/api/payment/webhook`
- Events: `checkout.session.completed`, `invoice.payment_succeeded`, `customer.subscription.deleted`, `customer.subscription.updated`

After creating, copy the **Signing secret** Stripe shows — that's
`STRIPE_WEBHOOK_SECRET`. Paste it into both frontend apps and redeploy.

## Cutover (when you have a new release)

See [`BLUE_GREEN.md`](./BLUE_GREEN.md) — five steps, manual UI clicks,
~2 minutes per cutover.

## What to do when something fails

| Symptom | Where to look |
|---|---|
| Container restarting silently | `docker logs <container>`; check binary size with `docker run --rm --entrypoint /usr/bin/stat <image> -c '%s' <bin_path>` (must be > 1 MiB) |
| `Temporary failure in name resolution` | The app isn't on `dokploy-network`. Verify `docker network inspect dokploy-network --format '{{range .Containers}}{{.Name}} {{end}}'` shows it |
| 502 Bad Gateway on the domain | Traefik can't reach the container. Check `traefik.enable=true` is set, the router rule's Host matches your domain, and the loadbalancer port is `5000` |
| `JWT_ACCESS_SECRET must be set` | Dokploy ate the multi-line PEM; re-enter using Dokploy's "Multi-line value" toggle |
| Stripe always returns 503 | `STRIPE_SECRET_KEY` or `STRIPE_WEBHOOK_SECRET` is unset on the frontend app |
| Both colors collide on Telegram (409) | Both backend apps have `COMPOSE_PROFILES=telegram`. Empty it on the idle one |
