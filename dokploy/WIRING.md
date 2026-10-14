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
| `FREE_TOOLS_COOKIE_SECRET` | — | — | — | — | — | — | optional | optional |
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

### Free online tools (`/tools/...`)

The four free tools are metered per browser per day (IP + a signed cookie),
counted in Valkey by the frontend backend. Two knobs, neither of them new
infrastructure:

* `INTERNAL_SYNC_SECRET` — already required and already identical across
  frontend and backend. It now also gates the bot's
  `/api/public/chart-reader/analyze`, the internal-only route the anonymous
  chart reader proxies to. Nothing to add; just do not let the two services
  drift apart, or the free reader answers 502 while the signed-in one works.
* `FREE_TOOLS_COOKIE_SECRET` — optional. Signs the anonymous-visitor cookie.
  Unset, it falls back to `INTERNAL_SYNC_SECRET`, which is fine; set it only if
  you want the quota identity rotatable on its own. With neither set, the
  frontend signs with a per-process random key and every restart hands the
  world a fresh allowance.

If Valkey is unreachable the tools keep working, uncounted — deliberately.

## Arbitrage: cost controls and what to paste (read before deploying it)

The arbitrage service is the one component whose cost is dominated by *inbound
market data*, not by users. One deployment pulled **33.2 GB in about 10 hours**
out of ~42 GB total host inbound, while the frontend took 26 MB and the backend
129 MB. So this is not a web-traffic problem and no amount of frontend caching
touches it. Two things caused it:

* **Profile workers.** `ARB_RUN_PROFILES=true` held roughly 50 persistent
  HTTPS/WSS connections to exchanges and EVM RPC providers.
* **The volatile screener.** It downloads the *complete* ticker universe from
  five exchanges every cycle, and used to do so every 30 seconds. It is a
  dashboard discovery job, not an execution feed.

### Everything expensive is now opt-in

The whole service sits behind a Compose profile, and each costly worker behind
its own flag, all defaulting to off:

| Value | Default | Turn on when |
|---|---|---|
| `COMPOSE_PROFILES=arbitrage` | unset (service not created) | you actually want the arbitrage service deployed |
| `ARB_RUN_PROFILES` | `false` | arbitrage trading is genuinely live |
| `VOLATILE_SCREENER_ENABLED` | `false` | the dashboard's volatile screen is wanted |
| `PERP_SPREAD_SCREENER_ENABLED` | `false` | the perp-spread table is wanted |
| `P2P_SCREENER_ENABLED` | `false` | the P2P (fiat <-> USDT) table is wanted; `P2P_SCREENER_FIATS` picks the currencies |
| `P2P_PAPER_BOTS_ENABLED` | `true` | set `false` to stop P2P paper bots; they only run where the P2P screener runs, and not with `ARB_RUN_PROFILES` |
| `P2P_RECORD_OUT` | unset | you want to backtest P2P later: a path (`.gz` recommended) on a mounted volume |
| `FUNDING_SCREENER_ENABLED` | `false` | the funding-rate arbitrage table (11 perp venues) is wanted |
| `TRIANGULAR_SCREENER_ENABLED` | `false` | the single-venue triangular table is wanted |
| `DEX_CEX_SCREENER_ENABLED` | `false` | the DEX vs CEX table is wanted; set `KYBERSWAP_CLIENT_ID` if KyberSwap issues you one |
| `STABLECOIN_SCREENER_ENABLED` | `false` | the stablecoin screen is wanted |
| `ARB_LATENCY_DISABLED` | `true` (hardcoded) | see the note below |

A missing or malformed `ARB_RUN_PROFILES` now means **API-only**, not enabled.
That inversion matters: the old code treated anything other than an explicit
`false`/`0`/`no` as "run everything", so a blank or typo'd value in Dokploy
silently started every active profile after a deploy.

`ARB_LATENCY_DISABLED=true` is written literally into the Compose file rather
than interpolated from the environment, precisely *because* the shared
deployment `.env` historically set it to `false`. Interpolation would let that
stale value defeat the safe default. If you need the latency monitor, edit the
Compose file deliberately — do not re-add an env var for it.

### Remove these stale values from the Dokploy environment panel

Old values left in the panel will still be honoured by `${VAR:-default}`
interpolation, which defeats every default above. Delete them outright rather
than setting them to `false`:

```
ARB_RUN_PROFILES=true
VOLATILE_SCREENER_ENABLED=true
VOLATILE_SCREENER_INTERVAL_SECS=30
PERP_SPREAD_SCREENER_ENABLED=true
STABLECOIN_SCREENER_ENABLED=true
ARB_LATENCY_DISABLED=false
ARB_TOKIO_WORKER_THREADS=4
```

Also confirm `COMPOSE_PROFILES` does not still list the research collectors
(`collector`, `l2-collector`, `bybit-l2-collector`,
`options-surface-collector`, `recorder`). Each is a continuous recorder and
should stay off unless a specific research task needs it.

Values actually found on the production host, for reference:

* `epochalquant-full-stack-ibvubd` (the stack that pulled the 33.2 GB) had
  `ARB_LATENCY_DISABLED="false"` sitting in its `.env`. This is exactly the
  value the hardcoded `true` above exists to defeat — delete it.
* There is a **second, older** Dokploy app, `arbitrage-arbitragefullstack-bx5cc5`,
  built from different images (`kunhah/arbitrage-bot`, `kunhah/arbitrage-web`)
  and its own `docker-compose.yml`. It is currently stopped, and its `.env`
  carries `ARB_RUN_PROFILES="true"`, `STABLECOIN_SCREENER_ENABLED="true"` and
  `POLYMARKET_DIPARB_ENABLED="true"`. **None of the hardening in this repo's
  Compose file applies to it** — it does not use `docker-compose.dokploy.yml`.
  Those are explicit enables, so the source-level opt-in defaults will not stop
  them either. If that app is still wanted, clear those values before starting
  it; if it is dead, delete the app so it cannot be started by accident.

### Production-safe default

Paste nothing. An ordinary deploy of `docker-compose.dokploy.yml` with none of
the above set gives you: no arbitrage container at all, and if you do add
`COMPOSE_PROFILES=arbitrage`, an API-only service that serves the dashboard and
opens no market-data connections until you enable a worker.

### Keep this one on

`TIMEFRAME_AGGREGATION_ENABLED` defaults to `true` and should stay there. It
makes the engine open **one** socket per `(broker, symbol)` at the finest active
timeframe and synthesize coarser candles locally. Turning it off multiplies
inbound exchange traffic by the number of active timeframes — it is a cost
*reduction*, not a feature to trim.

### When arbitrage is intentionally enabled

Market-data streams are shared process-wide, keyed by
`(venue, symbol, feed kind)`, so a second profile on the same market attaches to
the running stream instead of opening a duplicate connection. Exchange metadata
(listings, fee tables, symbol universes) is cached — `STABLECOIN_METADATA_CACHE_SECS`
(default 6 h) and `STABLECOIN_CATALOG_CACHE_SECS` (default 5 min) — while live
tickers are never cached. The latency monitor, when enabled, races endpoints
once and then checks only the incumbent plus one rotating challenger every
300 s, instead of sweeping every alternate endpoint every 20 s.

Verify from inside the process rather than by packet-counting the host:

```
GET /api/v1/observability
```

It reports active shared feeds, how many duplicate connections were avoided
(`feeds.reused`), requests and bytes per venue, cache hit rates, scanner run
counts, and which expensive workers are actually enabled.

### Expected cost when enabled

A measured five-exchange volatile scan uses ~1.85 MB inbound and ~130 KB
outbound. At the 300 s default that is roughly **22 MB/hour** (~220 MB per
10 hours) for that scanner — against 33.2 GB/10 h for the old configuration.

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
