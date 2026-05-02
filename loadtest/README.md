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
