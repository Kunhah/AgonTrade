# Operations — VPS / Dokploy runbook

This is the playbook for running EpochalQuant on a single Hostinger VPS
under Dokploy. It pulls together everything you need for **visibility,
isolation, defense, load testing, and backups** — the five things that
matter while you're still on a single VPS.

> Goal of this doc: when traffic goes up, *you find out before users do*,
> *you know what's about to break*, and *you can recover in minutes*.

## At a glance

| Concern | Where it lives | One-liner |
| --- | --- | --- |
| System metrics | [`monitoring/`](monitoring/) | Netdata, port 19999, IP-restricted |
| External uptime | [`monitoring/uptime_robot.md`](monitoring/uptime_robot.md) | UptimeRobot pings `/health` every 5 min |
| Load testing | [`loadtest/`](loadtest/) | k6 scripts, run from VPS or laptop |
| Backups | [`scripts/`](scripts/) | Cassandra snapshot, Valkey RDB, Postgres dump |
| Container limits | [`dokploy/`](dokploy/) | `cpus:` / `mem_limit:` per service |
| Edge rate limiting | [`dokploy/backend.compose.yml`](dokploy/backend.compose.yml) | Traefik per-IP limiter |
| App rate limiting | [`EpochalQuant_Frontend/backend/src/main.rs`](EpochalQuant_Frontend/backend/src/main.rs) | Governor on `/api/auth/*` etc. |
| Bandwidth accounting | [`scripts/vps_bandwidth_report.sh`](../scripts/vps_bandwidth_report.sh) | Public NIC separate from Docker bridge traffic |

## First-time setup on a fresh VPS

```bash
# 1. SSH in
ssh root@<VPS_IP>

# 2. Clone (or pull) the repo
cd /opt && git clone https://github.com/<you>/EpochalQuant.git
cd EpochalQuant

# 3. Install Netdata + custom alerts (replace with your home/office IP)
ALLOW_FROM=YOUR.HOME.IP.ADDR sudo bash monitoring/install_netdata.sh

# 4. Install k6 (see loadtest/README.md for the full apt steps)
curl -fsSL https://dl.k6.io/key.gpg | sudo gpg --dearmor -o /usr/share/keyrings/k6-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" \
  | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt update && sudo apt install -y k6

# 5. Schedule backups in cron
sudo crontab -e
# Add:
#   0 3 * * * /opt/EpochalQuant/scripts/cassandra_snapshot.sh    >>/var/log/cassandra_snapshot.log    2>&1
#   30 3 * * * /opt/EpochalQuant/scripts/valkey_backup.sh        >>/var/log/valkey_backup.log        2>&1
#   0 4 * * * /opt/EpochalQuant/scripts/postgres_backup.sh       >>/var/log/postgres_backup.log      2>&1
#   15 3 * * * /opt/EpochalQuant/scripts/cleanup_loadtest_bots.sh >>/var/log/cleanup_loadtest_bots.log 2>&1

# 6. Set up UptimeRobot (5 min)
#    See monitoring/uptime_robot.md
```

## The five questions

These are the only questions you need to be able to answer about the
deployment. If any of them are "I don't know," fix that first.

1. **What hits 80% first?** Run `loadtest/ramp.js`, watch Netdata.
2. **How many concurrent users can I handle?** Output of the ramp test.
3. **What happens when Cassandra is slow?** Look at
   `cassandra_cpu_saturation` alert + p95 latency during compaction.
4. **What happens if Valkey is full?** `docker exec valkey valkey-cli
   info memory` during the sustained test. `evicted_keys` should be 0
   under normal load.
5. **Does the stack recover from a spike?** Run `loadtest/spike.js`,
   check that p95 returns to baseline within 30s after the spike ends.

## Bandwidth budget

Use the public NIC—not `docker stats`—to decide whether the VPS transfer
allowance is at risk. Container Net I/O includes traffic over Docker's private
bridge, which is why Valkey and Cassandra can look huge despite not receiving
internet traffic.

```bash
sudo apt-get install -y vnstat   # once; retains daily/monthly interface history
sudo ./scripts/vps_bandwidth_report.sh
```

Normal production deploys intentionally leave all forward-market research off:

| Workload | Profile / setting | Default |
| --- | --- | --- |
| Binance/Bybit full tick L2 | `l2-research` | off |
| OI + all-market liquidations | `research-oi` | off |
| Deribit options snapshots | `research-options` | off |
| Stablecoin multi-venue scanner | `STABLECOIN_SCREENER_ENABLED` | off |

Enable one workload only for a deliberate capture window, then stop it again.
For example: `COMPOSE_PROFILES=l2-research docker compose -f docker-compose.dokploy.yml up -d`.
The L2 sample interval only reduces local writes; reducing its public ingress
requires fewer symbols or stopping the collector.

The Compose default reuses locally present images (`pull_policy: missing`). For
a planned release, set `EPOCHALQUANT_IMAGE_PULL_POLICY=always` for that one
deployment, preferably with immutable image tags; reset it to `missing`
afterward. This prevents routine reconciliations from downloading updated
`:latest` layers unexpectedly. The backend also never seeds historical market
data during startup; use `EPOCHALQUANT_SEED_PAST_DATA=1` only for a one-off,
operator-approved bootstrap.

## Defense layers (already in place)

```
  Internet
    │
    ▼
┌──────────┐  Traefik (Dokploy):
│ Traefik  │   - Lets Encrypt TLS
│          │   - per-IP rate limit (50 rps backend / 100 rps frontend)
│          │   - per-IP inflight cap (200 / 300)
│          │   - HTTP→HTTPS redirect
└────┬─────┘
     │
     ▼
┌──────────┐  Frontend (Axum + Governor):
│ Frontend │   - Governor per-route rate limit (1 rps on /api/auth/login)
│          │   - register burst 2, affiliate burst 3
│          │   - /health is unmetered (cheap)
└────┬─────┘
     │
     ▼
┌──────────┐  Backend (Axum):
│ Backend  │   - /health is unmetered
│          │   - JWT-protected admin routes
└────┬─────┘
     │
     ▼
┌──────────────────────────────┐
│ Postgres │ Cassandra │ Valkey│   Hard cgroup limits via mem_limit/cpus.
└──────────────────────────────┘   No cross-stack network exposure.
```

## Tuning the limits

Defaults are conservative. Override per-Dokploy-app in env:

| Var | Default | Notes |
| --- | --- | --- |
| `BACKEND_CPU_LIMIT` | 0.5 | Bump on the *active* color before cutover |
| `BACKEND_MEM_LIMIT` | 512m | |
| `FRONTEND_CPU_LIMIT` | 0.5 | |
| `FRONTEND_MEM_LIMIT` | 512m | |
| `CASSANDRA_CPU_LIMIT` | 1.0 | Bump if compactions are slow |
| `CASSANDRA_MEM_LIMIT` | 1536m | Must be > MAX_HEAP_SIZE + off-heap |
| `VALKEY_CPU_LIMIT` | 0.5 | |
| `VALKEY_MEM_LIMIT` | 768m | Must be > VALKEY_MAXMEMORY |
| `AGENT_CPU_LIMIT` | 0.5 | |
| `AGENT_MEM_LIMIT` | 384m | |
| `BACKEND_TRAEFIK_RPS` | 50 | Per source IP, sustained |
| `BACKEND_TRAEFIK_BURST` | 100 | |
| `BACKEND_TRAEFIK_INFLIGHT` | 200 | Concurrent in-flight per IP |
| `FRONTEND_TRAEFIK_RPS` | 100 | |
| `FRONTEND_TRAEFIK_BURST` | 200 | |
| `FRONTEND_TRAEFIK_INFLIGHT` | 300 | |

**Sum check:** with all defaults, hard mem_limit total =
`512+512+1536+768+384` ≈ 3.7 GB, leaving Postgres + OS + Netdata
headroom on a 4 GB VPS, comfortable on 8 GB. If you size up the VPS,
push the data-layer limits up first (Cassandra mem to 3 GB, Valkey to
1.5 GB) before bumping app containers — the bottleneck is almost
always I/O.

## When something is on fire

| Symptom | First check | Likely cause |
| --- | --- | --- |
| 502 from Traefik | `docker ps`, healthchecks | Backend container exited / OOM |
| 504 from Traefik | Backend logs for slow queries | Postgres or Cassandra lag |
| Latency climbing slowly over hours | Netdata RAM trend | Memory leak (capture heap) |
| 429 storms | Netdata network panel | Bot or runaway client |
| Cassandra slow + CPU pinned | `nodetool compactionstats` | Compaction backlog |
| Valkey slow | `valkey-cli info memory` | At maxmemory, evicting hot keys |
| Site unreachable but VPS up | Traefik logs | Cert renewal, label issue |
| VPS unreachable | Hostinger panel | Network / underlying host |

## Routine cadence

| Frequency | Action |
| --- | --- |
| Daily (cron) | Cassandra snapshot, Valkey RDB, Postgres dump |
| Weekly | Verify backups landed (`ls -lh /var/backups/*`) |
| Monthly | Restore Postgres dump into a throwaway container — proves backups work |
| Monthly | Run `loadtest/ramp.js` and compare p95 to last month |
| Per release | Rerun ramp test on the idle color before cutover |

## What's deliberately NOT here

Per the conversation that prompted this setup:

- ❌ Kubernetes
- ❌ Service mesh
- ❌ Distributed tracing
- ❌ Autoscaling
- ❌ Multi-region

Add them when the answers to the five questions force you to. Until
then, this loop — measure, load-test, fix the bottleneck, repeat —
teaches you more about the workload than any framework will.
