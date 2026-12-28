"""Convert the week-1 Zeek and Suricata samples into events.json.

Prototype mapping only: the real one comes from the agreed event schema.
Run: python convert_samples.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLES = HERE.parents[1] / "lab" / "samples" / "week1"

KEEP = {
    "conn": ["service", "duration", "orig_bytes", "resp_bytes", "conn_state", "history"],
    "dns": ["query", "qtype_name", "rcode_name", "answers"],
    "http": ["method", "host", "uri", "status_code", "user_agent", "resp_fuids"],
    "files": ["fuid", "mime_type", "seen_bytes", "sha256"],
    "ssl": ["server_name", "version", "established"],
}
# tools.py only knows the type "file", so files.log must not become type "files".
TYPE_NAMES = {"files": "file"}


def read_records(path):
    """Yield (line number, record) for every non-empty line, counting from 1."""
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if line.strip():
                yield line_no, json.loads(line)


def zeek_event(log, rec):
    return {
        "type": TYPE_NAMES.get(log, log),
        "uid": rec.get("uid"),
        "ts": datetime.fromtimestamp(rec["ts"], timezone.utc).isoformat(timespec="microseconds"),
        "src_ip": rec.get("id.orig_h"),
        "src_port": rec.get("id.orig_p"),
        "dst_ip": rec.get("id.resp_h"),
        "dst_port": rec.get("id.resp_p"),
        **{field: rec.get(field) for field in KEEP[log]},  # .get(): fields can be missing
    }


def alert_event(rec):
    local_time = datetime.fromisoformat(rec["timestamp"])  # text with +0200
    alert = rec["alert"]
    return {
        "type": "alert",
        "uid": None,  # Suricata has no Zeek uid
        "ts": local_time.astimezone(timezone.utc).isoformat(timespec="microseconds"),
        "src_ip": rec.get("src_ip"),
        "src_port": rec.get("src_port"),
        "dst_ip": rec.get("dest_ip"),
        "dst_port": rec.get("dest_port"),
        "signature": alert.get("signature"),
        "signature_id": alert.get("signature_id"),
        "severity": alert.get("severity"),
    }


def convert(samples=SAMPLES):
    events = []

    def add(event, file, line_no):
        event_id = f"evt_{len(events) + 1:06d}"
        events.append({"event_id": event_id, **event, "raw_ref": {"file": file, "line": line_no}})

    for log in KEEP:
        for line_no, rec in read_records(samples / "zeek" / f"{log}.log"):
            add(zeek_event(log, rec), f"zeek/{log}.log", line_no)
    for line_no, rec in read_records(samples / "alerts.json"):
        add(alert_event(rec), "alerts.json", line_no)
    return events


if __name__ == "__main__":
    events = convert()
    (HERE / "events.json").write_text(json.dumps(events, indent=1) + "\n", encoding="utf-8")
    print(len(events), "events")
