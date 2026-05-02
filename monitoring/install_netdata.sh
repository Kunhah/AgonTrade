#!/usr/bin/env bash
# Install and configure Netdata on the Hostinger VPS.
#
# Usage (as root or with sudo):
#   sudo bash monitoring/install_netdata.sh
#
# After install, dashboard is at:
#   http://YOUR_VPS_IP:19999
#
# IMPORTANT: by default Netdata binds to all interfaces. Either:
#   - put it behind a Traefik basic-auth route, or
#   - firewall port 19999 to your IP only (recommended for a VPS), or
#   - bind it to localhost and SSH-tunnel.
# This script does the firewall lockdown for you (UFW). Edit ALLOW_FROM
# below to match your home/office IP.

set -euo pipefail

ALLOW_FROM="${ALLOW_FROM:-}"   # e.g. ALLOW_FROM=203.0.113.4 sudo -E bash …

if [[ $EUID -ne 0 ]]; then
  echo "must be run as root" >&2
  exit 1
fi

echo "==> installing Netdata (kickstart, stable channel, no telemetry)"
curl -fsSL https://get.netdata.cloud/kickstart.sh -o /tmp/netdata-kickstart.sh
sh /tmp/netdata-kickstart.sh \
    --non-interactive \
    --stable-channel \
    --disable-telemetry

echo "==> deploying custom alert thresholds"
SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
install -m 0644 "${SRC_DIR}/netdata/health.d/"*.conf /etc/netdata/health.d/ 2>/dev/null || true

# Reload alerts without a full restart.
if command -v netdatacli >/dev/null 2>&1; then
  netdatacli reload-health || true
fi

if [[ -n "$ALLOW_FROM" ]] && command -v ufw >/dev/null 2>&1; then
  echo "==> firewalling port 19999 to ${ALLOW_FROM} only"
  ufw allow from "$ALLOW_FROM" to any port 19999 proto tcp || true
  ufw deny 19999/tcp || true
  ufw --force enable || true
fi

systemctl restart netdata
systemctl enable netdata

echo
echo "Netdata is up. Open http://$(hostname -I | awk '{print $1}'):19999"
echo "If you see nothing, check: systemctl status netdata"
