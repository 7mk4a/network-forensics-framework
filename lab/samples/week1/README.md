# Week 1 sample: Zeek and Suricata output

Real tool output from one small lab capture, for designing the common event schema.
Made by Ahmed Ehab on 25 December 2026. For what the Zeek fields mean, see `docs/notes/zeek-logs-cheatsheet.md`.

## Files

| File | Lines | Content |
|---|---|---|
| `zeek/conn.log` | 9 | Connections |
| `zeek/dns.log` | 4 | DNS queries and answers |
| `zeek/http.log` | 2 | HTTP requests |
| `zeek/files.log` | 2 | Files seen in HTTP, with MD5, SHA1 and SHA256 |
| `zeek/ssl.log` | 1 | TLS connection |
| `zeek/packet_filter.log` | 1 | Zeek's own capture filter; not network traffic |
| `alerts.json` | 42 | Suricata alerts only, taken from `eve.json` |

Every file has one JSON object per line.

## The capture

The PCAP is not in Git. It is shared in the team Google Drive folder.

| | |
|---|---|
| File | `week1_lab.pcap` |
| Drive | https://drive.google.com/file/d/1Yv7sx4tHb5qb3aLGIo_7uu51p4pRGICk/view |
| SHA-256 | `915632990400f1677ab13b7abe961979bc81e13079a4aaa314d37e6561003ccf` |
| Packets | 71 |
| Duration | 4.67 seconds |
| First packet | 2026-12-25 13:33:40.318699 (Cairo, UTC+2) |
| Size | 13 kB |

## Tool versions

| Tool | Version |
|---|---|
| Zeek | 9.0.2, Docker image `zeek/zeek:lts` |
| Suricata | 8.0.9, rules from `suricata-update` on 25 December 2026 |
| System | Ubuntu 24.04 in a VMware VM |

## How it was made

### 1. Local test page

The guide uses `testmynids.org` to trigger a Suricata alert. On 25 December 2026 that site answered with status 200 but without the expected text, so no alert was possible. I served the same text from a local container instead:

```bash
mkdir -p www/uid
echo "uid=0(root) gid=0(root) groups=0(root)" > www/uid/index.html
docker run -d --rm --name nids-test -v "$PWD/www":/usr/share/nginx/html:ro nginx:alpine
TESTIP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' nids-test)
```

### 2. Capture

Container traffic uses `docker0`, not `ens33`, so both interfaces were captured and merged.

```bash
sudo resolvectl flush-caches
sudo tcpdump -i ens33 -Z $USER -w part_ens33.pcap &
sudo tcpdump -i docker0 -Z $USER -w part_docker0.pcap &
sleep 3
dig example.com
curl -s http://example.com/ > /dev/null
curl -s https://example.org/ > /dev/null
curl -s http://$TESTIP/uid/index.html
curl -s --max-time 5 http://10.255.255.1      # no reply: gives a conn_state of S0
sleep 2
sudo pkill tcpdump
sleep 1
mergecap -F pcap -w week1_lab.pcap part_ens33.pcap part_docker0.pcap
docker stop nids-test
capinfos week1_lab.pcap
sha256sum week1_lab.pcap
```

### 3. Zeek

Run from the `zeek/` folder, with the PCAP one level up:

```bash
docker run --rm -v "$PWD/..":/data -w /data/zeek zeek/zeek:lts \
  zeek -C -r /data/week1_lab.pcap LogAscii::use_json=T frameworks/files/hash-all-files
```

### 4. Suricata

Run from the `suricata/` folder:

```bash
sudo suricata -r ../week1_lab.pcap -l . -k none
jq -c 'select(.event_type=="alert")' eve.json > alerts.json
```

## Suricata alerts

| Count | SID | Signature | Severity | Meaning |
|---|---|---|---|---|
| 1 | 2100498 | GPL ATTACK_RESPONSE id check returned root | 2 | The planned test alert |
| 37 | 2200074 | SURICATA TCPv4 invalid checksum | 3 | Noise |
| 4 | 2200075 | SURICATA UDPv4 invalid checksum | 3 | Noise |

The checksum alerts come from capturing on the machine that sent the traffic: packets are recorded before their checksum is filled in. They are kept because real input will contain noise like this.

**Fields that describe an alert**

- What matched: `alert.signature`, `alert.signature_id`, `alert.category`, `alert.severity` (a lower number is more serious).
- Where: `src_ip`, `src_port`, `dest_ip`, `dest_port`, `proto`.

## Notes for the event schema

- **Time formats differ.** Zeek `ts` is seconds since 1970 in UTC. Suricata `timestamp` is ISO text with a local offset (`+0200`).
- **Direction can differ.** Zeek's `id.orig_h` is always the side that opened the connection. Suricata's `src_ip` is the sender of the packet that matched. For the test alert, `src_ip` is the server (`172.17.0.2`), while Zeek's `id.orig_h` is the client (`172.17.0.1`).
- **No shared ID.** Suricata's `flow_id` does not match Zeek's `uid`. Here they are linked by IPs, ports and time: the test alert (port 41526) is Zeek connection `Cqiam8uYBb1U1ubp`. Enabling Community ID in both tools would give a shared ID.
- **Fields can be missing.** For example, `service` is absent from two `conn.log` lines.
- **Zeek field names contain dots**, such as `id.orig_h`.
- `104.18.43.178` in `conn.log` was not part of the test. It is the end of a connection opened before the capture, probably background traffic.
