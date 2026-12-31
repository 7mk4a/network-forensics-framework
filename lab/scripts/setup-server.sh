#!/usr/bin/env bash
# Set up lab-server (10.10.10.20): nginx, SSH, DNS for *.lab.test.
#   1. adapter on NAT:    sudo ./setup-server.sh install
#   2. adapter on vmnet2: sudo ./setup-server.sh network ens33
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "run with sudo" >&2; exit 1; }

install_all() {
    # Written before dnsmasq is installed: with its default settings it cannot
    # start, because systemd-resolved already uses port 53 on 127.0.0.53.
    mkdir -p /etc/dnsmasq.d
    cat > /etc/dnsmasq.d/lab.conf <<'CONF'
bind-dynamic
listen-address=10.10.10.20
# Never forward: the lab has no internet, and only lab names should resolve.
no-resolv
no-hosts
address=/lab.test/10.10.10.20
CONF
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y \
        nginx openssh-server dnsmasq tcpdump ethtool curl dnsutils

    mkdir -p /var/www/lab-www /var/www/lab-files
    echo '<html><body><h1>Lab web server</h1><a href="/about">About</a></body></html>' \
        > /var/www/lab-www/index.html
    echo '<html><body><h1>About</h1><p>Isolated lab network.</p></body></html>' \
        > /var/www/lab-www/about.html

    # A small valid PDF, the same bytes every time, so its hash can be documented.
    python3 - /var/www/lab-files/report.pdf <<'PY'
import sys
text = b"BT /F1 18 Tf 72 720 Td (Lab test report) Tj ET"
objects = [
    b"<</Type/Catalog/Pages 2 0 R>>",
    b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
    b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R"
    b"/Resources<</Font<</F1 5 0 R>>>>>>",
    b"<</Length %d>>stream\n%s\nendstream" % (len(text), text),
    b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
]
out, offsets = b"%PDF-1.4\n", []
for number, body in enumerate(objects, 1):
    offsets.append(len(out))
    out += b"%d 0 obj%s\nendobj\n" % (number, body)
xref = len(out)
out += b"xref\n0 6\n0000000000 65535 f \n"
out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
out += b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % xref
open(sys.argv[1], "wb").write(out)
PY

    cat > /etc/nginx/sites-available/lab <<'CONF'
server {
    listen 80;
    server_name www.lab.test;
    root /var/www/lab-www;
    location / { try_files $uri $uri.html $uri/ =404; }
}
server {
    listen 80;
    server_name files.lab.test;
    root /var/www/lab-files;
}
CONF
    ln -sf /etc/nginx/sites-available/lab /etc/nginx/sites-enabled/lab
    rm -f /etc/nginx/sites-enabled/default
    nginx -t
    systemctl enable --now ssh
    systemctl restart nginx dnsmasq
    "$(dirname "$0")/quiet-background.sh"
    echo "Installed. Now switch the adapter to vmnet2, then run: sudo $0 network <interface>"
}

set_network() {
    local interface=${1:?"interface name needed, see: ip -br link"}
    hostnamectl set-hostname lab-server
    # No gateway on purpose: the lab has no route out.
    cat > /etc/netplan/90-lab.yaml <<CONF
network:
  version: 2
  ethernets:
    $interface:
      dhcp4: false
      dhcp6: false
      addresses: [10.10.10.20/24]
      nameservers:
        addresses: [10.10.10.20]
CONF
    chmod 600 /etc/netplan/90-lab.yaml
    netplan apply
    sleep 3
    systemctl restart dnsmasq
    ip -br addr show "$interface"
}

case "${1:-}" in
    install) install_all ;;
    network) set_network "${2:-}" ;;
    *) echo "usage: sudo $0 install | network <interface>" >&2; exit 1 ;;
esac
