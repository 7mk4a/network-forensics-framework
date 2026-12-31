#!/usr/bin/env bash
# Set up lab-victim (10.10.10.10), the "user" machine.
#   1. adapter on NAT:    sudo ./setup-victim.sh install
#   2. adapter on vmnet2: sudo ./setup-victim.sh network ens33
#   3. test:              ./setup-victim.sh check
set -euo pipefail

need_root() { [ "$(id -u)" -eq 0 ] || { echo "run with sudo" >&2; exit 1; }; }

set_network() {
    local interface=${1:?"interface name needed, see: ip -br link"}
    hostnamectl set-hostname lab-victim
    # No gateway on purpose: the lab has no route out.
    cat > /etc/netplan/90-lab.yaml <<CONF
network:
  version: 2
  ethernets:
    $interface:
      dhcp4: false
      dhcp6: false
      addresses: [10.10.10.10/24]
      nameservers:
        addresses: [10.10.10.20]
CONF
    chmod 600 /etc/netplan/90-lab.yaml
    netplan apply
    sleep 3
    ip -br addr show "$interface"
}

check() {
    local failed=0
    result() { if [ "$1" = ok ]; then echo "OK    $2"; else echo "FAIL  $2"; failed=1; fi; }
    if [ "$(dig +short +time=3 +tries=1 www.lab.test)" = 10.10.10.20 ]; then r=ok; else r=bad; fi
    result $r "www.lab.test resolves to 10.10.10.20"
    if curl -sf -m 5 -o /dev/null http://www.lab.test/about; then r=ok; else r=bad; fi
    result $r "web server answers"
    if curl -sf -m 5 -o /dev/null http://files.lab.test/report.pdf; then r=ok; else r=bad; fi
    result $r "file server answers"
    if ping -c 1 -W 2 8.8.8.8 >/dev/null 2>&1; then r=bad; else r=ok; fi
    result $r "8.8.8.8 is not reachable (no internet)"
    if ip route | grep -q '^default'; then r=bad; else r=ok; fi
    result $r "no default route"
    return $failed
}

case "${1:-}" in
    install)
        need_root
        apt-get update
        DEBIAN_FRONTEND=noninteractive apt-get install -y \
            tcpdump curl dnsutils openssh-client ethtool iputils-ping
        "$(dirname "$0")/quiet-background.sh"
        echo "Installed. Now switch the adapter to vmnet2, then run: sudo $0 network <interface>" ;;
    network) need_root; set_network "${2:-}" ;;
    check) check ;;
    *) echo "usage: $0 install | network <interface> | check" >&2; exit 1 ;;
esac
