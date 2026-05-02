# Monitoring

Two layers:

1. **Netdata** — system-internal. Real-time CPU/RAM/disk/container
   metrics on the VPS itself. Free, one-line install.
2. **UptimeRobot** — external probe. Tells you when the *outside world*
   sees the site as down. Free tier is fine.

## Install

```bash
# On the VPS (as root)
sudo ALLOW_FROM=YOUR.HOME.IP.ADDRESS bash monitoring/install_netdata.sh
```

That:
- Installs Netdata stable
- Drops the custom alert configs into `/etc/netdata/health.d/`
- Locks port 19999 to your IP via UFW (if `ALLOW_FROM` is set)
- Reloads the alert engine

Then open `http://VPS_IP:19999` in your browser.

## Set up notifications

Netdata ships with Discord/Slack/email/Telegram support. Edit
`/etc/netdata/health_alarm_notify.conf` on the VPS — see
`netdata/health.d/notifications.example.conf` in this repo for the
shape of it. **Do not commit your real webhook URL.**

```bash
# After editing health_alarm_notify.conf
sudo /usr/libexec/netdata/plugins.d/alarm-notify.sh test
```

## Custom alerts

Live in `monitoring/netdata/health.d/`. The install script copies them
to `/etc/netdata/health.d/`. To update later:

```bash
sudo cp monitoring/netdata/health.d/*.conf /etc/netdata/health.d/
sudo netdatacli reload-health
```

What's covered:

| Alert | When it fires |
| --- | --- |
| `epochalquant_cpu_pressure` | system CPU > 85% for 5 min |
| `epochalquant_ram_pressure` | system RAM > 90% for 3 min |
| `epochalquant_disk_fill_root` | `/` over 90% |
| `epochalquant_disk_fill_var` | `/var/lib/docker` over 90% |
| `cassandra_cpu_saturation` | Cassandra container CPU pinned 5 min |
| `valkey_evictions` | Valkey container CPU sustained pressure |
| `backend_cpu_saturation` | Backend-blue container CPU pinned |

Tune the thresholds in the `.conf` files as you learn the workload.

## External monitoring

See [`uptime_robot.md`](uptime_robot.md) for the UptimeRobot setup.

## What you get for free

Netdata auto-detects and graphs:

- **Postgres** (via the `go.d/postgres.conf` collector — already enabled
  by default if it can find a running postgres container)
- **Cassandra** via JMX (enable the `go.d/jmx.conf` collector if you
  want write/read latency split out — not strictly needed at this scale)
- **Docker** containers — CPU, RAM, network, blkio per container, with
  zero configuration
- **Systemd** units, SSH login attempts, kernel events

You don't have to wire any of that up — opening the dashboard is enough.

## Health endpoints (already in code)

| Service | Endpoint | Returns |
| --- | --- | --- |
| backend (`EpochalQuant_Bot`) | `/health` | 200 with status |
| agent (`EpochalQuant_Agent`) | `/health` | `"ok"` |
| frontend (`EpochalQuant_Frontend`) | `/health` | 200 (added in this change) |

These are what Dokploy's compose `healthcheck:` blocks call, what
UptimeRobot polls, and what k6 hits in the load tests.
