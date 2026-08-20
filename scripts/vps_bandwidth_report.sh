#!/usr/bin/env bash
# Report public-interface counters separately from Docker's per-container
# counters. Docker includes bridge traffic in the latter, so it is not a VPS
# transfer bill by itself.
set -euo pipefail

iface="${1:-}"
if [[ -z "$iface" ]]; then
  iface="$(ip route show default 2>/dev/null | awk '/default/ {print $5; exit}')"
fi

if [[ -z "$iface" ]]; then
  echo "Could not determine the default public network interface." >&2
  exit 1
fi

echo "Public interface: $iface"
if command -v vnstat >/dev/null 2>&1; then
  echo
  echo "== Provider-relevant daily transfer (vnStat) =="
  vnstat -i "$iface" -d
else
  echo
  echo "== Interface counters since boot (install vnstat for daily/monthly history) =="
  ip -s link show dev "$iface"
fi

echo
echo "== Docker counters (includes internal bridge traffic; diagnostic only) =="
docker stats --no-stream --format 'table {{.Name}}\t{{.NetIO}}'

echo
echo "== Established external TCP peers =="
ss -Htn state established 2>/dev/null \
  | awk '$4 !~ /^(127\\.|::1|172\\.(1[6-9]|2[0-9]|3[0-1])\\.|10\\.|192\.168\.)/ {print}' \
  | sort | uniq -c | sort -nr | head -40 || true
