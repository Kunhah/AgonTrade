# Load testing — k6 against the Hostinger VPS

These scripts let you hammer the deployed stack and find out **what breaks
first** (CPU, memory, Cassandra disk, Valkey, the auth path) before real
traffic does it for you.

## Quick start (run from the VPS)

```bash
# 1. Install k6 once
sudo apt update
sudo apt install -y gnupg software-properties-common
curl -fsSL https://dl.k6.io/key.gpg | sudo gpg --dearmor -o /usr/share/keyrings/k6-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" \
  | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt update && sudo apt install -y k6

# 2. Smoke test
k6 run loadtest/basic.js

# 3. Ramp test (where does p95 break?)
k6 run -e BASE_URL=https://epochalquant.cloud loadtest/ramp.js

# 4. Spike test (does it recover?)
k6 run -e BASE_URL=https://epochalquant.cloud loadtest/spike.js

# 5. Sustained test — leave it running 30 minutes, watch Netdata for creep
k6 run -e BASE_URL=https://epochalquant.cloud -e DURATION=30m loadtest/sustained.js

# 6. Real auth path — Postgres + Valkey + JWT (use a dedicated test user!)
k6 run \
  -e BASE_URL=https://epochalquant.cloud \
  -e TEST_EMAIL=loadtest@example.com \
  -e TEST_PASSWORD='set-a-strong-one' \
  loadtest/login_flow.js
```

> Running k6 from the same VPS as the stack means k6 competes for CPU.
> Numbers are conservative (real capacity is slightly higher). For a
> truer test, run k6 from a second VPS or your laptop.

## What to watch while a test is running

Open three terminals:

| Terminal | Command | What it shows |
| --- | --- | --- |
| 1 | `k6 run …` | request rate, latency, error % |
| 2 | `docker stats` | per-container CPU, RAM, network |
| 3 | Netdata at `http://VPS_IP:19999` | system-wide CPU, RAM, disk I/O, per-process |

You're looking for **the first thing that hits 80%**. That's your bottleneck.

## Healthy signals

- p95 latency stable as VUs climb
- `http_req_failed` near 0
- CPU under 80%, RAM not climbing without coming back down
- Cassandra container disk I/O bursts (compactions) but recovers

## Warning signals

- p95 latency climbs faster than load
- 5xx errors (429s are fine — that's rate limiting working)
- One container pinned at 100% CPU
- RAM growing every minute and never releasing (leak)
- Cassandra disk I/O saturated

## Safety rules

1. **Run during low-traffic hours.** This is controlled stress, not chaos.
2. **Start small.** 20 → 50 → 100 VUs. Don't jump to 500.
3. **Don't load-test billing.** `/api/payment/*` hits Stripe — you'll spam
   their API and get rate-limited. Stick to read-only / auth paths.
4. **Use a dedicated test user.** Never load-test with a real account.
5. **Watch for 5xx.** If you see them, stop and investigate before
   pushing harder.

## Running k6 in Docker (no install)

```bash
docker run --rm -i grafana/k6 run - <loadtest/basic.js
```

## Endpoints worth testing

| Path | Stack it exercises |
| --- | --- |
| `/health` (frontend) | Axum router, Traefik routing |
| `/api/health` (backend) | Backend, Postgres ping, Valkey ping |
| `/api/auth/login` | Postgres auth, Valkey sessions, JWT signer |
| `/api/blog/posts` | Backend → Cassandra read path |

Add more in `login_flow.js`-style scripts as you go. Tag each request
(`tags: { endpoint: 'name' }`) so the k6 summary breaks down per-endpoint.

## Interpreting the summary

```
http_req_duration..............: avg=42ms  p(95)=180ms  p(99)=420ms
http_req_failed................: 0.00%  ✓ 0  ✗ 6000
http_reqs......................: 6000   100/s
```

- `p(95)` is the number to optimize. If it doubles between VUS=20 and
  VUS=100, the next VPS class (or a horizontal scale) is on the horizon.
- `http_req_failed` over 1% under normal load = something's wrong.

## After the test

Ask yourself the five questions:

1. What hit 80% first? (CPU? RAM? disk? a specific container?)
2. How many concurrent users did p95 stay healthy at?
3. Did Cassandra slow down? (disk I/O / compaction)
4. Did Valkey hit its `maxmemory`? (`docker exec valkey valkey-cli info memory`)
5. Did the stack recover after the spike, or stay degraded?

That gives you the bottleneck. Fix it, repeat.

---

## Active-bot capacity test (different ceiling, different test)

The k6 scripts above measure **HTTP throughput** — they tell you how
many requests/second the stack can serve. That is *not* the same as
asking how many **active trading bots** the backend can run.

### Why it's different

Each active bot in EpochalQuant is a HashMap entry inside the trading
engine, not a tokio task. On every market kline tick, a single
`websocket_signal_loop` walks the entire HashMap and runs
`strategy.analyze()` per bot. The first wall is therefore:

  **CPU per `strategy.analyze()` × N active bots, per kline**

backed up by a `broadcast::channel(1000)` that *silently drops kline
signals* if the consumer falls behind. That dropped-signal warning is
the actual ceiling indicator — not HTTP latency, not Cassandra latency.

### How to run it

Prereqs (one-time, manual):

1. Pick or create a test user. Upgrade them to Enterprise tier so the
   `active_bots` cap is effectively unlimited — the `start_bot`
   handler re-checks the tier at activation time, so the admin
   override doesn't bypass it.
2. Grab `INTERNAL_SYNC_SECRET` from the Dokploy backend env (that's
   the value the `x-internal-admin-secret` header carries).
3. Any login credentials for the JWT (does not need to be the target
   user — admin override + `target_user_id` does the rest).

Run the sweep from your laptop:

```bash
RUN_ID=$(date +%s)

python3 loadtest/bot_capacity.py \
  --base-url https://api.epochalquant.cloud \
  --admin-email admin@yourdomain.com \
  --admin-password '...' \
  --admin-secret "$INTERNAL_SYNC_SECRET" \
  --target-user-id <enterprise-user-uuid> \
  --run-id "$RUN_ID" \
  --count 100 \
  --mode sweep
```

While that's running, **on the VPS**:

```bash
bash /opt/EpochalQuant/loadtest/observe_backend.sh
```

That tails the live backend container and shows the only thing that
actually matters: `docker stats` CPU% + log lines matching
`lagged on broadcast`. First time you see that string under load, you
have your ceiling for this strategy config.

Repeat at higher counts (`--count 500`, `--count 1000`) reusing the
same `--run-id` — the state file accumulates bot IDs across runs so
teardown gets everything. When done:

```bash
python3 loadtest/bot_capacity.py \
  --base-url ... --admin-email ... --admin-password '...' \
  --admin-secret "$INTERNAL_SYNC_SECRET" \
  --target-user-id <uuid> --run-id "$RUN_ID" \
  --mode teardown
```

### Auto-cleanup options

By default `--mode sweep` leaves bots running so you can observe. You
have two ways to make cleanup automatic:

1. **Per-run timer (`--auto-teardown-after`).** After the reconcile
   wait, hold for N seconds and then delete every bot the run created.
   `Ctrl-C` during the hold runs teardown immediately, so you can stop
   early once you've seen what you need:

   ```bash
   python3 loadtest/bot_capacity.py ... \
     --count 1000 \
     --auto-teardown-after 600     # observe for 10 minutes, then nuke
   ```

   State is persisted incrementally during creation, so even SIGKILL
   leaves the run-id file intact for a later manual `--mode teardown`.

2. **Nightly safety-net cron.** [`scripts/cleanup_loadtest_bots.sh`](../scripts/cleanup_loadtest_bots.sh)
   runs on the VPS, scans Cassandra for any bot whose name starts with
   `loadtest_bot_` and is older than 24 h (configurable via
   `AGE_THRESHOLD_HOURS`), and deletes them directly. Catches orphans
   from crashed scripts, lost state files, or partial runs.

   Install once:

   ```bash
   # First time — confirm it would do the right thing
   DRY_RUN=1 sudo /opt/EpochalQuant/scripts/cleanup_loadtest_bots.sh

   # Then add to root crontab
   sudo crontab -e
   # 15 3 * * * /opt/EpochalQuant/scripts/cleanup_loadtest_bots.sh \
   #     >>/var/log/cleanup_loadtest_bots.log 2>&1
   ```

   The 24 h threshold means it won't touch bots from a currently-running
   test. Tune with `AGE_THRESHOLD_HOURS` if you do longer-running
   sweeps.

### What "the ceiling" looks like

| Signal | Where | Meaning |
| --- | --- | --- |
| Backend CPU pins at cgroup limit | `docker stats backend-blue` | `strategy.analyze()` is CPU-bound. Bump `BACKEND_CPU_LIMIT`. |
| `lagged on broadcast` in logs | `docker logs backend-blue` | Consumer too slow — bots are missing kline ticks **silently**. Hard wall. |
| Reconcile latency climbs | backend logs `reconcile_loop` | The `is_active=true` count query is taking real time. |
| Valkey memory climbs | `docker exec valkey valkey-cli info memory` | Per-bot state caching nearing `--maxmemory`. |

The strategy config matters a lot — a bot running EMA+RSI hits a
much higher ceiling than one with an ML model. Test the strategy
mix you actually expect to run, not the cheapest one.

### What this test does NOT exercise

- **Market data ingestion.** The WebSocket feed is shared; this test
  doesn't strain it.
- **Real trade execution.** `simulation_mode: true` is set by default
  so no broker calls fire. Real-trade capacity is bounded by broker
  rate limits, not by anything inside the backend.
- **Horizontal scaling.** Right now there's one backend instance per
  color; bots get distributed via HRW to that one instance. With
  multiple instances, the ceiling multiplies roughly linearly until
  Cassandra reconcile or shared Valkey becomes the bottleneck.
