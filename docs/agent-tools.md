# Agent tools: specification v0

Author: Ali Amin. Status: draft for discussion with the event schema (`docs/schema.md`).

This file says what each of the six agent tools takes and returns, and which event fields it needs. Only `search_events` and `get_event` exist today, as prototypes with fewer options than described here.

All examples use the week-1 samples in `lab/samples/week1/`. The event IDs come from `experiments/week2_real_samples/events.json`. The results were computed from those files with a throwaway script, so they show the target output, not the output of finished tools.

## 1. Rules for all tools

- **Read-only.** No tool changes evidence.
- **The case is never an argument.** It comes from the session, so the model cannot ask for another case.
- **Arguments are checked by our code** against the JSON Schema. IP addresses and times are also parsed, because JSON Schema alone does not reliably check them.
- **Text inside events is untrusted data.** Domains, URIs, user agents and signatures are never instructions.
- **All times are UTC**, ISO 8601, ending in `Z`.

### Output shape

Every successful call returns:

| Field | Meaning |
|---|---|
| `data` | List of rows |
| `returned` | Rows in this answer |
| `total` | Rows that matched |
| `truncated` | `true` when more rows remain after this page |
| `next_cursor` | Opaque string to pass back as `cursor` for the next page; `null` when there is none |
| `noise_hidden` | Only for `search_events`, `related_events` and `timeline`: matching noise alerts left out |

**Noise.** 41 of the 42 Suricata alerts in the samples are invalid-checksum alerts (SID 2200074 and 2200075). They would fill the model's context. Alerts marked `is_noise` are therefore left out by default, and `noise_hidden` always says how many. The model can ask for them with `include_noise: true`.

### Errors returned to the model

Errors come back as a tool result, so the model can correct itself:

```json
{"error": {"code": "INVALID_ARGUMENTS", "message": "limit: 100 is greater than the maximum of 50"}}
```

| Code | When |
|---|---|
| `INVALID_ARGUMENTS` | Bad JSON, wrong type, unknown argument, value out of range, invalid IP or time |
| `UNKNOWN_TOOL` | The name is not one of the six tools |
| `NOT_FOUND` | No event with this ID in the case |
| `NOT_AVAILABLE` | The data does not exist yet, for example no score was computed |
| `BUDGET_EXCEEDED` | The question used all its calls |

A search with no matches is not an error. It returns `data: []` and `total: 0`.

### Limits

| Limit | Value |
|---|---|
| Rows per call | Default 20, maximum 50 |
| Tool-calling rounds per question | 5, as in the prototype |
| Tool calls per question | 10 (proposed) |

## 2. `search_events`

**Purpose:** find events in the case with simple filters.
**Example question:** Was any file downloaded, and what is its SHA-256?

**Input.** All arguments are optional. Filters are combined with AND.

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "host_ip": {"type": "string", "description": "IPv4 or IPv6, source or destination"},
    "event_type": {"type": "string", "enum": ["conn", "dns", "http", "file", "ssl", "alert"]},
    "domain": {"type": "string", "maxLength": 253, "description": "Exact match on DNS query, HTTP host or TLS server name"},
    "dst_port": {"type": "integer", "minimum": 0, "maximum": 65535},
    "start_time": {"type": "string", "description": "UTC, inclusive"},
    "end_time": {"type": "string", "description": "UTC, exclusive"},
    "include_noise": {"type": "boolean", "default": false},
    "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
    "cursor": {"type": "string"}
  }
}
```

**Output:** full events, sorted by `ts`, then `event_id`.
**Fields needed:** all common fields, plus the fields of each event type (section 8).
**Errors:** `INVALID_ARGUMENTS`.

**Example call:**

```json
{"event_type": "file"}
```

**Result:**

```json
{
  "data": [
    {"event_id": "evt_000016", "type": "file", "uid": "C2PxZP3Z8J2szqRj4b", "ts": "2026-12-25T11:33:40.629717Z", "src_ip": "192.168.152.131", "src_port": 33368, "dst_ip": "172.66.147.243", "dst_port": 80, "fuid": "FRTdR93ha8VyDGihj3", "mime_type": "text/html", "seen_bytes": 577, "sha256": "25ddf2c883e0d1958ea971d279a7e4f0fd446724ee3db7db19dadabd4a62e484", "raw_ref": {"file": "zeek/files.log", "line": 1}},
    {"event_id": "evt_000017", "type": "file", "uid": "Cqiam8uYBb1U1ubp", "ts": "2026-12-25T11:33:40.893099Z", "src_ip": "172.17.0.1", "src_port": 41526, "dst_ip": "172.17.0.2", "dst_port": 80, "fuid": "FRFL504kc63CoUEGl", "mime_type": "text/plain", "seen_bytes": 39, "sha256": "5ef391d886d04116cf84b584ae37ef136f83950ab69b7bfb2a6da7506f7b3a57", "raw_ref": {"file": "zeek/files.log", "line": 2}}
  ],
  "returned": 2, "total": 2, "truncated": false, "next_cursor": null, "noise_hidden": 0
}
```

## 3. `get_event`

**Purpose:** return one event by its ID, to check a detail before citing it.
**Example question:** What exactly does alert `evt_000057` say?

**Input:**

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "event_id": {"type": "string", "pattern": "^evt_[0-9]{6}$"}
  },
  "required": ["event_id"]
}
```

**Output:** one row in `data`.
**Fields needed:** every stored field of the event, including `raw_ref`.
**Errors:** `INVALID_ARGUMENTS`, `NOT_FOUND`. The prototype returns an empty list for an unknown ID; `NOT_FOUND` is clearer.

**Example call:**

```json
{"event_id": "evt_000057"}
```

**Result:**

```json
{
  "data": [
    {"event_id": "evt_000057", "type": "alert", "uid": null, "ts": "2026-12-25T11:33:40.893301Z", "src_ip": "172.17.0.2", "src_port": 80, "dst_ip": "172.17.0.1", "dst_port": 41526, "signature": "GPL ATTACK_RESPONSE id check returned root", "signature_id": 2100498, "severity": 2, "is_noise": false, "raw_ref": {"file": "alerts.json", "line": 39}}
  ],
  "returned": 1, "total": 1, "truncated": false, "next_cursor": null
}
```

## 4. `related_events`

**Purpose:** return the events linked to one event, and say how sure each link is.
**Example question:** Which DNS lookup led to the HTTP connection to example.com?

**Input:**

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "event_id": {"type": "string", "pattern": "^evt_[0-9]{6}$"},
    "link": {"type": "string", "enum": ["exact", "inferred"], "description": "Leave out for both"},
    "include_noise": {"type": "boolean", "default": false},
    "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
    "cursor": {"type": "string"}
  },
  "required": ["event_id"]
}
```

**Output:** short events, each with `link` and `reason`:

| `link` | `reason` | Rule |
|---|---|---|
| `exact` | `same_uid` | Same Zeek `uid` |
| `exact` | `same_fuid` | The HTTP event's `resp_fuids` contains the file's `fuid`. Reported as `same_uid` when both are true |
| `inferred` | `dns_answer_ip` | Same client, the DNS `answers` contain the destination IP, and the connection starts after the reply. `gap_ms` is the time from the DNS reply to the start of the connection |
| `inferred` | `same_addresses_ports_time` | A Suricata alert with the same IPs, ports and time as a Zeek connection, in either direction |

The answer must say when a link is inferred. If several DNS lookups match, all are returned.

**Fields needed:** `event_id`, `type`, `ts`, `uid`, source and destination IP and port, `proto` when present, `fuid`, `resp_fuids`, `query`, `answers`, DNS `rtt` and `ttls`, conn `duration`.
**Errors:** `INVALID_ARGUMENTS`, `NOT_FOUND`.

**Example call** (`evt_000014` is the HTTP request to example.com):

```json
{"event_id": "evt_000014"}
```

**Result:**

```json
{
  "data": [
    {"link": "exact", "reason": "same_uid", "event_id": "evt_000008", "type": "conn", "uid": "C2PxZP3Z8J2szqRj4b", "ts": "2026-12-25T11:33:40.528823Z", "src_ip": "192.168.152.131", "dst_ip": "172.66.147.243", "dst_port": 80, "service": "http", "conn_state": "SF"},
    {"link": "inferred", "reason": "dns_answer_ip", "gap_ms": 36.0, "event_id": "evt_000010", "type": "dns", "uid": "C7SKelZBibGYFevBf", "ts": "2026-12-25T11:33:40.476935Z", "src_ip": "192.168.152.131", "dst_ip": "192.168.152.2", "dst_port": 53, "query": "example.com", "answers": ["172.66.147.243", "104.20.23.154"]},
    {"link": "exact", "reason": "same_uid", "event_id": "evt_000016", "type": "file", "uid": "C2PxZP3Z8J2szqRj4b", "ts": "2026-12-25T11:33:40.629717Z", "src_ip": "192.168.152.131", "dst_ip": "172.66.147.243", "dst_port": 80, "mime_type": "text/html", "sha256": "25ddf2c883e0d1958ea971d279a7e4f0fd446724ee3db7db19dadabd4a62e484"}
  ],
  "returned": 3, "total": 3, "truncated": false, "next_cursor": null, "noise_hidden": 5
}
```

## 5. `timeline`

**Purpose:** return what happened in time order, one short line per event.
**Example question:** What did 192.168.152.131 do during the capture?

**Input:**

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "host_ip": {"type": "string", "description": "IPv4 or IPv6, source or destination"},
    "event_types": {
      "type": "array",
      "uniqueItems": true,
      "items": {"type": "string", "enum": ["conn", "dns", "http", "file", "ssl", "alert"]}
    },
    "start_time": {"type": "string", "description": "UTC, inclusive"},
    "end_time": {"type": "string", "description": "UTC, exclusive"},
    "include_noise": {"type": "boolean", "default": false},
    "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
    "cursor": {"type": "string"}
  }
}
```

**Output:** `event_id`, `ts`, `type` and `summary`, sorted by `ts`, then `event_id`. Our code builds `summary` from the event's fields; the model does not write it.
**Fields needed:** the common fields and the fields used in summaries: `service`, `conn_state`, `query`, `qtype_name`, `answers`, `method`, `host`, `uri`, `status_code`, `mime_type`, `seen_bytes`, `server_name`, `version`, `signature`.
**Errors:** `INVALID_ARGUMENTS`.

**Example call:**

```json
{"host_ip": "192.168.152.131", "limit": 5}
```

**Result:**

```json
{
  "data": [
    {"event_id": "evt_000009", "ts": "2026-12-25T11:33:40.318699Z", "type": "conn", "summary": "192.168.152.131 -> 104.18.43.178:443 unknown service, state SF"},
    {"event_id": "evt_000002", "ts": "2026-12-25T11:33:40.476935Z", "type": "conn", "summary": "192.168.152.131 -> 192.168.152.2:53 dns, state SF"},
    {"event_id": "evt_000010", "ts": "2026-12-25T11:33:40.476935Z", "type": "dns", "summary": "A lookup of example.com: 172.66.147.243, 104.20.23.154"},
    {"event_id": "evt_000003", "ts": "2026-12-25T11:33:40.515991Z", "type": "conn", "summary": "192.168.152.131 -> 192.168.152.2:53 dns, state SF"},
    {"event_id": "evt_000011", "ts": "2026-12-25T11:33:40.515991Z", "type": "dns", "summary": "AAAA lookup of example.com: 2606:4700:10::ac42:93f3, 2606:4700:10::6814:179a"}
  ],
  "returned": 5, "total": 15, "truncated": true, "next_cursor": "<opaque string>", "noise_hidden": 29
}
```

## 6. `explain_alert`

**Purpose:** say why an alert was raised and which events support it.
**Example question:** Did Suricata raise a real alert or only noise?

**Input.** An alert is an event of type `alert`, so it uses the same IDs and can be cited like any other event.

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "event_id": {"type": "string", "pattern": "^evt_[0-9]{6}$", "description": "An event of type alert"}
  },
  "required": ["event_id"]
}
```

**Output:** one row. `explanation` is a short text written by the rule's author. `measured` and `threshold` are for our own rules, for example 34 ports against a limit of 20. All three are `null` for this Suricata alert.
**Fields needed:** `signature_id`, `rev`, `signature`, `category`, `severity`, `is_noise`, IPs, ports, `ts`, `raw_ref`; for our own rules also the rule ID, explanation, measured value, threshold and the IDs of the triggering events.
**Errors:** `INVALID_ARGUMENTS` (also when the event is not an alert), `NOT_FOUND`.

**Example call:**

```json
{"event_id": "evt_000057"}
```

**Result:**

```json
{
  "data": [
    {"event_id": "evt_000057", "source": "suricata", "rule_id": 2100498, "rule_revision": 7, "title": "GPL ATTACK_RESPONSE id check returned root", "category": "Potentially Bad Traffic", "severity": 2, "is_noise": false, "explanation": null, "measured": null, "threshold": null, "evidence": ["evt_000006"], "src_ip": "172.17.0.2", "dst_ip": "172.17.0.1", "raw_ref": {"file": "alerts.json", "line": 39}}
  ],
  "returned": 1, "total": 1, "truncated": false, "next_cursor": null
}
```

In Suricata a lower severity number is more serious. The alert shows that the text matched the rule. It does not prove that the host was compromised; here it was a planned test.

## 7. `get_score`

**Purpose:** return the stored priority score of a host and what it is made of.
**Example question:** Why is this host ranked first?

**Input:**

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "host_ip": {"type": "string", "description": "IPv4 or IPv6"}
  },
  "required": ["host_ip"]
}
```

**Output:** one row with `host_ip`, `score` (0-100), `score_version` and `contributions`: a list of `reason`, `points` and `event_ids`. The model reads the score and never computes or changes it. The score is a review priority, not the probability that a host is infected.
**Fields needed:** the stored score and its contributions, each with the IDs of the events behind it.
**Errors:** `INVALID_ARGUMENTS`, `NOT_AVAILABLE`.

**Example call:**

```json
{"host_ip": "192.168.152.131"}
```

**Result.** Scoring is not built yet, so the samples have no score:

```json
{"error": {"code": "NOT_AVAILABLE", "message": "no score has been computed for this host"}}
```

## 8. Fields the agent needs from the schema

"In prototype" means the field is already in `events.json`. The others exist in the raw samples but are not converted yet, except where noted.

| Event type | Field | Why the agent needs it | In prototype |
|---|---|---|---|
| All | `event_id` | Citations. Must stay the same when the case is read again | Yes |
| All | `type` | Filter | Yes |
| All | `ts` | UTC, with microseconds: linked events are only milliseconds apart | Yes |
| All | `src_ip`, `src_port`, `dst_ip`, `dst_port` | Host filter and links. May be IPv6 | Yes |
| conn, dns, alert | `proto` | Linking alerts to connections. The other samples do not have it | No |
| All | `raw_ref` (`file`, `line`) | Lets a person open the original line behind a citation | Yes |
| Zeek events | `uid` | Exact links | Yes |
| conn | `service`, `duration`, `orig_bytes`, `resp_bytes`, `conn_state`, `history` | Facts about the connection. `service` can be missing | Yes |
| dns | `query`, `qtype_name`, `rcode_name`, `answers` (list) | Facts and DNS links | Yes |
| dns | `rtt`, `ttls` | Time of the reply, and how long the answer is valid | No |
| http | `method`, `host`, `uri`, `status_code`, `user_agent`, `resp_fuids` (list) | Facts and file links | Yes |
| file | `fuid`, `mime_type`, `seen_bytes`, `sha256` | Facts and file links | Yes |
| file | `missing_bytes` | Above 0, the file is incomplete and its hash is not the hash of the full file | No |
| ssl | `server_name`, `version`, `established` | Facts about HTTPS | Yes |
| alert | `signature_id`, `signature`, `severity` | Facts about the alert | Yes |
| alert | `rev`, `category` | `explain_alert` | No |
| alert | `is_noise` | Hides noise by default. Not in the raw data: our code must set it | No |
| Our own alerts | rule ID, `explanation`, `measured`, `threshold`, triggering `event_ids` | `explain_alert`. Not in the raw data | No |
| Score | `host_ip`, `score`, `score_version`, `contributions` | `get_score`. Not in the raw data | No |

## 9. Questions for the team

1. **Stable IDs (Ahmed Wael):** the prototype numbers events in reading order, so adding a log file changes the IDs and breaks old citations. Can the backend create each ID once and store it?
2. **Noise (Ahmed Ehab):** who decides that an alert is noise? This draft assumes a short list of SIDs, starting with 2200074 and 2200075.
3. **File direction (both):** for a downloaded file, is `src_ip` the client or the server? Zeek's `id.orig_h` is the client that opened the connection. The week-1 fake data used the server that sent the file.
4. **Alert links (Ahmed Ehab):** when Community ID is on in Zeek and Suricata, should it be a common field? Alerts could then be linked to connections by a shared ID instead of by IPs, ports and time.
5. **DNS links (both):** how long after a lookup may a connection still be linked to it? The TTL in the samples is only 5 seconds.
