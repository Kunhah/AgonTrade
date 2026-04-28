# EpochalQuant blue/green deploy on Dokploy

This directory holds five Compose files, each meant to be deployed as a
separate Dokploy "Compose" application. Together they replace the old
monolithic `docker-compose.dokploy.yml`.

## What gets deployed

| Dokploy app    | Compose file              | Replicas        | Notes                                       |
| -------------- | ------------------------- | --------------- | ------------------------------------------- |
| eq-cassandra   | `cassandra.compose.yml`   | 1               | Shared. Never touched on app deploys.       |
| eq-valkey      | `valkey.compose.yml`      | 1               | Shared. Never touched on app deploys.       |
| eq-postgres    | (Dokploy database preset) | 1               | Use Dokploy's built-in Postgres service.    |
| eq-agent       | `agent.compose.yml`       | 1               | Shared. No blue/green.                      |
| eq-backend-blue   | `backend.compose.yml`  | 1               | Trading bot platform, blue color.           |
| eq-backend-green  | `backend.compose.yml`  | 1               | Trading bot platform, green color.          |
| eq-frontend-blue  | `frontend.compose.yml` | 1               | Web app, blue color.                        |
| eq-frontend-green | `frontend.compose.yml` | 1               | Web app, green color.                       |

All eight apps live on Dokploy's `dokploy-network` (overlay, attachable).
That's how cross-stack DNS resolution works (frontend can reach `agent`,
`cassandra`, `valkey` by name).

## One-time setup

### 1. Create the Dokploy Postgres service

In Dokploy's UI: Databases → New Postgres → name it `eq-postgres`. Copy the
connection URL it gives you. You'll paste this as `POSTGRES_DATABASE_URL`
in every other app's env.

### 2. Deploy the data layer

Create three Dokploy Compose apps, point each at the matching file in this
directory (or paste the contents):

- `eq-cassandra` → `cassandra.compose.yml`
- `eq-valkey` → `valkey.compose.yml`
- `eq-agent` → `agent.compose.yml` (set `GROQ_API_KEY` or equivalent)

Deploy them. Verify each shows healthy in Dokploy.

### 3. Deploy the four app stacks

Create four Compose apps. **All four point at the same compose file inside
this directory** (you'll paste the same compose content in each). The
difference between them is the env vars set in the Dokploy UI.

#### eq-backend-blue
Compose: `backend.compose.yml`. Env:
```
STACK_COLOR=blue
TRAEFIK_ENABLE=true
COMPOSE_PROFILES=telegram
JWT_ACCESS_SECRET=<paste your Ed25519 private PEM>
JWT_PUBLIC_SECRET=<paste your Ed25519 public PEM>
MASTER_ENCRYPTION_KEY=<32-byte base64 key>
PASSWORD_PEPPER=<random secret>
POSTGRES_DATABASE_URL=<the URL Dokploy gave you for eq-postgres>
TELOXIDE_TOKEN=<your Telegram bot token>
BACKEND_APP_DOMAIN=api.epochalquant.cloud
BACKEND_CPU_LIMIT=2.0
BACKEND_MEM_LIMIT=2g
```

#### eq-backend-green
Same compose file, env differs:
```
STACK_COLOR=green
TRAEFIK_ENABLE=false
COMPOSE_PROFILES=
# Same JWT_*, MASTER_ENCRYPTION_KEY, PASSWORD_PEPPER, POSTGRES_DATABASE_URL.
# TELOXIDE_TOKEN can be omitted while inactive (compose only requires it
# when COMPOSE_PROFILES=telegram).
BACKEND_APP_DOMAIN=api.epochalquant.cloud
# Idle resources — bump these only when scaling green up before cutover.
BACKEND_CPU_LIMIT=0.25
BACKEND_MEM_LIMIT=384m
```

#### eq-frontend-blue
Compose: `frontend.compose.yml`. Env:
```
STACK_COLOR=blue
TRAEFIK_ENABLE=true
FRONTEND_APP_DOMAIN=epochalquant.cloud
FRONTEND_WWW_DOMAIN=www.epochalquant.cloud
JWT_ACCESS_SECRET=<same as backend>
JWT_PUBLIC_SECRET=<same as backend>
MASTER_ENCRYPTION_KEY=<same as backend>
PASSWORD_PEPPER=<same as backend>
POSTGRES_DATABASE_URL=<same URL as backend>
RESEND_API_KEY=<your Resend key, if using>
STRIPE_SECRET_KEY=<your Stripe live key>
STRIPE_WEBHOOK_SECRET=<your Stripe webhook secret>
STRIPE_PRICE_BASIC_MONTHLY=price_...
# (and the rest of the price/product IDs)
FRONTEND_CPU_LIMIT=2.0
FRONTEND_MEM_LIMIT=2g
```

#### eq-frontend-green
Same compose file, env differs:
```
STACK_COLOR=green
TRAEFIK_ENABLE=false
# All other vars same as blue.
FRONTEND_CPU_LIMIT=0.25
FRONTEND_MEM_LIMIT=384m
```

### 4. Point DNS at the host

In your Hostinger DNS:
- `A @ → <your VPS IP>` (apex)
- `CNAME www → epochalquant.cloud`
- `A api → <your VPS IP>` (for `api.epochalquant.cloud`)

Wait for propagation. Visit `https://epochalquant.cloud` — should hit the
blue frontend, which calls `backend-blue` over the `dokploy-network`.

## Cutover (deploying a new release)

The cutover idiom is: build new image → soak in green → flip flags →
scale blue down. Five-step checklist.

### Step 1 — push new images

```bash
./scripts/publish_images.sh
```

This builds, smoke-tests, and pushes to the registry under the `:latest`
tag. The smoke test is in [scripts/publish_images.sh](../scripts/publish_images.sh)
and refuses to push silently corrupted binaries (auto-recovers via
no-cache rebuild on a single retry).

### Step 2 — scale up green and pull the new image

In Dokploy, on `eq-backend-green` and `eq-frontend-green`:
- Set `BACKEND_CPU_LIMIT=2.0`, `BACKEND_MEM_LIMIT=2g` (or your prod values).
- Same for frontend equivalents.
- Click "Redeploy". This pulls `:latest` (per `pull_policy: always`) and
  starts the green containers at production capacity.

### Step 3 — soak

Green is running but Traefik isn't routing public traffic to it
(`TRAEFIK_ENABLE=false`). Verify it's healthy by hitting it directly on
the dokploy-network:

```bash
docker exec <traefik_container> sh -c 'wget -qO- http://eq-frontend-green-frontend-green-1:5000/health'
docker exec <traefik_container> sh -c 'wget -qO- http://eq-backend-green-backend-green-1:5000/health'
```

(Container names will look like `<dokploy-app>-<service>-1`. Adjust to
match what `docker ps` shows.)

If `/health` returns 200 from both, green is ready.

### Step 4 — flip the flags

In Dokploy env panel, swap `TRAEFIK_ENABLE` on **all four** apps:

| App                | Before | After |
| ------------------ | ------ | ----- |
| eq-frontend-blue   | true   | false |
| eq-backend-blue    | true   | false |
| eq-frontend-green  | false  | true  |
| eq-backend-green   | false  | true  |

Also swap `COMPOSE_PROFILES` on backend (telegram only runs on the live color):

| App               | Before     | After    |
| ----------------- | ---------- | -------- |
| eq-backend-blue   | telegram   | (empty)  |
| eq-backend-green  | (empty)    | telegram |

Save the env changes and click "Redeploy" on each app. Traefik picks up
the new label set within seconds. **Public traffic now hits green.**

### Step 5 — scale blue down

On `eq-backend-blue` and `eq-frontend-blue`:
- Set CPU/MEM limits back to idle values (e.g. 0.25 / 384m).
- Redeploy.

Blue is now warm-standby for instant rollback.

## Rollback

Reverse Step 4: flip `TRAEFIK_ENABLE` and `COMPOSE_PROFILES` back. Blue
takes traffic again. Total time: under a minute. No DB rewind needed
because all migrations are additive (see below).

## Migration discipline

Both colors share Postgres and Cassandra. During cutover, both colors are
running at once and both write to the same DB. Therefore:

- **All schema changes must be backward-compatible.** Add new columns as
  nullable. Never DROP, RENAME, or change a type in place.
- **Don't remove a code path that writes a column** until you've shipped
  the version that no longer reads it AND the previous version no longer
  matters for rollback.
- **Long-running data migrations** (backfills) run as one-off jobs, not
  as part of the boot sequence. The `connect()` retry in
  `shared/postgres.rs` handles startup races, not data migrations.

If you ever need a breaking schema change, take a maintenance window:
shut down green entirely, flip blue's TRAEFIK_ENABLE off, run the
migration, bring blue back, restore green. That's not blue/green
anymore — it's a planned outage with a backup color ready.

## Why the Traefik labels look the way they do

Each color uses its own router name (`eq-frontend-blue` vs
`eq-frontend-green`) so the labels don't collide on the same router key
inside Traefik. Both routers match the same `Host()` rule, but only the
one with `traefik.enable=true` is loaded — Traefik treats the disabled
container as if its labels weren't there. That's the cleanest pattern:
no priority numbers to remember, no weighted load balancing, just one
container reachable at a time.

## Telegram caveat

Telegram's bot API allows exactly one process per token to long-poll. If
both colors run telegram simultaneously, the older one gets `409
Conflict` and the bot bounces. That's why telegram is gated behind
`COMPOSE_PROFILES=telegram` and you should set it on **only one color at
a time**.

If you ever need cross-color zero-downtime telegram, use two BotFather
tokens (one per color) and configure your Telegram channel to interact
with whichever bot is currently live. Most teams accept the 10–30s gap
during cutover instead.
