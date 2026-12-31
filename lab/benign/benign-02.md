# benign-02: file download and SSH

Benign traffic from the isolated lab in `docs/lab-network.md`. The PCAP is on the team Drive, not in Git.

## Ground truth

**Benign. Expected alerts: none.** The detection rules of weeks 9-11 must stay quiet on this capture.

## What was run

On `lab-victim`, with `lab/scripts/benign-traffic.sh`:

| Time (UTC) | Command |
|---|---|
| 2026-12-31T12:37:29.037Z | `curl -s -O http://files.lab.test/report.pdf` |
| 2026-12-31T12:37:31.054Z | `ssh -o BatchMode=yes ahmed@10.10.10.20 'ls; exit'` |

The step times come from the clock of `lab-victim`. The packet times come from `lab-server`, whose clock was about 0.74 seconds behind.

## Capture

|  |  |
|---|---|
| File | `benign-02.pcap` |
| Drive | https://drive.google.com/file/d/11cTumAQ96mlb3fYSXf-yao3kGJTBTTP9/view |
| SHA-256 | `01efb20bfc40120b9b2a1417c9fa6ed5c1e96e1a6e1479337c6ba43c3034faa8` |
| Packets | 218 |
| Size | 30699 bytes |
| Duration | 9.74 seconds |
| First packet (UTC) | 2026-12-31T12:37:20.850045+00:00 |
| Captured on | `lab-server`, with `lab/scripts/capture.sh` |

## Hosts

| IP | Host |
|---|---|
| 10.10.10.10 | lab-victim |
| 10.10.10.20 | lab-server |

## What is in the capture

| Traffic | Packets |
|---|---|
| 80 failed DNS lookups of `ntp.ubuntu.com` | 160 |
| 2 DNS lookups of `files.lab.test` (A and AAAA) | 4 |
| HTTP download of `/report.pdf`, 200 | 10 |
| SSH login with a key, running `ls` | 44 |

No packet has a bad checksum.

**The DNS burst is not part of the scenario, and it is benign.** All 80 lookups happen in the first 0.02 seconds, about 7 seconds before the first step. `ntp.ubuntu.com` is Ubuntu's default time server, so this is most likely the time sync of `lab-victim` retrying, because the lab DNS server refuses every outside name. It is kept as a useful test: a rule that counts DNS queries or failed lookups must not alert here. Time sync is turned off for later captures.

The SHA-256 of `report.pdf` in Zeek's `files.log` is `16cd51277c7b99a1f6289c9e2451e08be407f3b98fe3d227585809d4c5ae4025`, the same as the file saved on `lab-victim`.

## Tools

| Tool | Version | Command |
|---|---|---|
| Zeek | zeek version 9.0.2 | `zeek -C -r /data/benign-02.pcap LogAscii::use_json=T frameworks/files/hash-all-files policy/protocols/conn/community-id-logging` |
| Suricata | This is Suricata version 8.0.9 RELEASE | `suricata -r benign-02.pcap -l . -k none` |

Zeek recorded 84 connections.

## Suricata alerts

Suricata raised none. It ran with 53,821 rules loaded.

## One connection in both tools

The Community ID is `1:leDsENfNzcufvfhP0hOAs37ipP8=`.

|  | Zeek `conn.log` | Suricata `eve.json` (flow) |
|---|---|---|
| Tool's own ID | `uid` CElQhA1vqhY6HHmZYd | `flow_id` 805725837664910 |
| From | 10.10.10.10:40256 | 10.10.10.10:40256 |
| To | 10.10.10.20:22 | 10.10.10.20:22 |
| `community_id` | 1:leDsENfNzcufvfhP0hOAs37ipP8= | 1:leDsENfNzcufvfhP0hOAs37ipP8= |
