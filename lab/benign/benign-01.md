# benign-01: web browsing

Benign traffic from the isolated lab in `docs/lab-network.md`. The PCAP is on the team Drive, not in Git.

## Ground truth

**Benign. Expected alerts: none.** The detection rules of weeks 9-11 must stay quiet on this capture.

## What was run

On `lab-victim`, with `lab/scripts/benign-traffic.sh`:

| Time (UTC) | Command |
|---|---|
| 2026-12-31T12:36:39.046Z | `dig www.lab.test` |
| 2026-12-31T12:36:41.071Z | `curl -s http://www.lab.test/` |
| 2026-12-31T12:36:43.091Z | `curl -s http://www.lab.test/about` |

The step times come from the clock of `lab-victim`. The packet times come from `lab-server`, whose clock was about 0.74 seconds behind.

## Capture

|  |  |
|---|---|
| File | `benign-01.pcap` |
| Drive | https://drive.google.com/file/d/1tzLA4Cbo7pBcrZupUUDroAcWjVs_g088/view |
| SHA-256 | `c171caaa48700dbcbcb3c1a4efc526c351510f4fce45e5ff475a5fa7cfa7b08a` |
| Packets | 32 |
| Size | 3670 bytes |
| Duration | 16.50 seconds |
| First packet (UTC) | 2026-12-31T12:36:25.853375+00:00 |
| Captured on | `lab-server`, with `lab/scripts/capture.sh` |

## Hosts

| IP | Host |
|---|---|
| 10.10.10.10 | lab-victim |
| 10.10.10.20 | lab-server |

## What is in the capture

| Traffic | Packets |
|---|---|
| 5 DNS lookups of `www.lab.test` (3 A, 2 AAAA) | 10 |
| 2 HTTP requests, `/` and `/about`, both answered with 200 | 20 |
| ARP between the two machines | 2 |

The AAAA lookups are answered with REFUSED, because the lab has no IPv6 names. No packet has a bad checksum.

## Tools

| Tool | Version | Command |
|---|---|---|
| Zeek | zeek version 9.0.2 | `zeek -C -r /data/benign-01.pcap LogAscii::use_json=T frameworks/files/hash-all-files policy/protocols/conn/community-id-logging` |
| Suricata | This is Suricata version 8.0.9 RELEASE | `suricata -r benign-01.pcap -l . -k none` |

Zeek recorded 7 connections.

## Suricata alerts

Suricata raised none. It ran with 53,821 rules loaded.

## One connection in both tools

The Community ID is `1:q91rGkTJj89Q7vmmByv+7vdMwAI=`.

|  | Zeek `conn.log` | Suricata `eve.json` (flow) |
|---|---|---|
| Tool's own ID | `uid` CKLWTn2JgfzMlse472 | `flow_id` 663863085915646 |
| From | 10.10.10.10:56272 | 10.10.10.10:56272 |
| To | 10.10.10.20:80 | 10.10.10.20:80 |
| `community_id` | 1:q91rGkTJj89Q7vmmByv+7vdMwAI= | 1:q91rGkTJj89Q7vmmByv+7vdMwAI= |
