#!/usr/bin/env python3
"""Write the manifest of a benign capture from the real tool output.

Run on the analysis VM after analyze.sh, with <name>-steps.tsv next to the PCAP:
    python3 make_manifest.py benign-01.pcap --purpose "Web browsing" \
        --drive-link https://drive.google.com/... > benign-01.md
"""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HOSTS = {"10.10.10.10": "lab-victim", "10.10.10.20": "lab-server", "10.10.10.30": "lab-attacker"}


def read_json_lines(path):
    if not path.exists():  # Zeek writes no file when a log would be empty
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def capinfos(pcap):
    """Return packet count, duration, first packet and size, tab separated."""
    out = subprocess.run(
        ["capinfos", "-T", "-r", "-M", "-S", "-c", "-u", "-a", "-s", str(pcap)],
        check=True, capture_output=True, text=True, env={"TZ": "UTC", "PATH": "/usr/bin:/bin"},
    ).stdout.strip().split("\t")
    return out[1:]


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |" for row in rows]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pcap", type=Path)
    parser.add_argument("--purpose", required=True)
    parser.add_argument("--drive-link", required=True)
    args = parser.parse_args()

    base = args.pcap.with_suffix("")
    conns = read_json_lines(base / "zeek" / "conn.log")
    eve = read_json_lines(base / "suricata" / "eve.json")
    steps = [s.split("\t") for s in Path(f"{base}-steps.tsv").read_text().splitlines()]
    tools = dict(s.split("\t", 1) for s in (base / "tools.tsv").read_text().splitlines())

    flows = {e["community_id"]: e for e in eve if e["event_type"] == "flow" and "community_id" in e}
    match = next((c for c in conns if c["proto"] == "tcp" and c.get("community_id") in flows), None)
    if match is None:
        sys.exit("No community_id appears in both conn.log and eve.json. Check that it is on in both.")
    flow = flows[match["community_id"]]

    info = capinfos(args.pcap)
    seen = {c[k] for c in conns for k in ("id.orig_h", "id.resp_h")}
    alerts = Counter(
        (e["alert"]["signature_id"], e["alert"]["signature"], e["alert"]["severity"])
        for e in eve if e["event_type"] == "alert"
    )
    if alerts:
        rows = [(n, *key, "TODO: why this is noise") for key, n in alerts.most_common()]
        alert_text = table(["Count", "SID", "Signature", "Severity", "Why it is noise"], rows)
    else:
        alert_text = "Suricata raised none."

    print(f"""# {base.name}: {args.purpose}

Benign traffic from the isolated lab in `docs/lab-network.md`. The PCAP is on the team Drive, not in Git.

## Ground truth

**Benign. Expected alerts: none.** The detection rules of weeks 9-11 must stay quiet on this capture.

## What was run

On `lab-victim`, with `lab/scripts/benign-traffic.sh`:

{table(["Time (UTC)", "Command"], [(s[0], f"`{s[2]}`") for s in steps])}

## Capture

{table(["", ""], [
    ("File", f"`{args.pcap.name}`"),
    ("Drive", args.drive_link),
    ("SHA-256", f"`{hashlib.sha256(args.pcap.read_bytes()).hexdigest()}`"),
    ("Packets", info[0]),
    ("Size", f"{info[1]} bytes"),
    ("Duration", f"{float(info[2]):.2f} seconds"),
    ("First packet (UTC)", datetime.fromtimestamp(float(info[3]), timezone.utc).isoformat()),
    ("Captured on", "`lab-server`, with `lab/scripts/capture.sh`"),
])}

## Hosts

{table(["IP", "Host"], [(ip, HOSTS.get(ip, "multicast, broadcast or unexpected: explain")) for ip in sorted(seen)])}

## Tools

{table(["Tool", "Version", "Command"], [
    ("Zeek", tools["zeek_version"], f"`{tools['zeek_command']}`"),
    ("Suricata", tools["suricata_version"], f"`{tools['suricata_command']}`"),
])}

Zeek recorded {len(conns)} connections.

## Suricata alerts

{alert_text}

## One connection in both tools

The Community ID is `{match["community_id"]}`.

{table(["", "Zeek `conn.log`", "Suricata `eve.json` (flow)"], [
    ("Tool's own ID", f"`uid` {match['uid']}", f"`flow_id` {flow['flow_id']}"),
    ("From", f"{match['id.orig_h']}:{match['id.orig_p']}", f"{flow['src_ip']}:{flow['src_port']}"),
    ("To", f"{match['id.resp_h']}:{match['id.resp_p']}", f"{flow['dest_ip']}:{flow['dest_port']}"),
    ("`community_id`", match["community_id"], flow["community_id"]),
])}""")


if __name__ == "__main__":
    main()
