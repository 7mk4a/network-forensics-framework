#!/usr/bin/env bash
# Stop Ubuntu Desktop's own background traffic, so a capture holds only the scenario.
#   sudo ./quiet-background.sh      (run by both setup scripts)
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "run with sudo" >&2; exit 1; }

# connectivity-check.ubuntu.com
if [ -d /etc/NetworkManager ]; then
    mkdir -p /etc/NetworkManager/conf.d
    printf '[connectivity]\nenabled=false\n' > /etc/NetworkManager/conf.d/99-lab.conf
    systemctl reload NetworkManager || true
fi
# ntp.ubuntu.com
timedatectl set-ntp false || true
# Snap store, mDNS, package updates
for unit in snapd.socket snapd.service avahi-daemon.socket avahi-daemon.service \
    apt-daily.timer apt-daily-upgrade.timer; do
    systemctl disable --now "$unit" 2>/dev/null || echo "note: $unit not present"
done
# Location lookups
systemctl mask --now geoclue.service 2>/dev/null || true
echo "Background traffic stopped."
