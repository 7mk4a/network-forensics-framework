#!/usr/bin/env bash
# Record a scenario on lab-server until Ctrl+C.
#   sudo ./capture.sh ens33 benign-01
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "run with sudo" >&2; exit 1; }
interface=${1:?"usage: sudo $0 <interface> <name>"}
name=${2:?"usage: sudo $0 <interface> <name>"}
[ ! -e "$name.pcap" ] || { echo "$name.pcap already exists; not overwriting it" >&2; exit 1; }

# Capturing here gives real checksums only for packets that ARRIVE. Our own
# replies are recorded before the network card fills their checksum in, so
# offloading is turned off too. The other options keep packets at wire size.
for option in tx tso gso gro; do
    ethtool -K "$interface" "$option" off 2>/dev/null || echo "note: cannot turn off $option"
done

echo "Capturing to $name.pcap. Run the scenario on lab-victim, then press Ctrl+C here."
trap : INT
# 10.10.10.1 is the VMware host's own adapter; its broadcasts are not part of the lab.
tcpdump -i "$interface" -U -w "$name.pcap" 'not host 10.10.10.1' || true
if [ -n "${SUDO_USER:-}" ]; then chown "$SUDO_USER": "$name.pcap"; fi
sha256sum "$name.pcap"
