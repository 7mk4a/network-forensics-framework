# Common event schema (draft v0.1)

Status: **draft for review**, week 2. Owner: Ahmed Wael. Reviewers: Ahmed Ehab (tool output),
Ali Amin (agent tools). Becomes the first database migration in week 3.

This file answers three questions:

1. Which tables hold a case, its evidence and the results of each tool run.
2. How Zeek and Suricata output become one kind of row (`events`) that rules, scoring and the
   AI agent can query the same way.
3. The contract between a tool worker and its normalizer.

Everything here was checked against the week-1 samples in `lab/samples/week1/`.

---

## 1. Design rules

| Rule | Why |
|---|---|
| Every event keeps a pointer to the exact line it came from (`raw_ref`). | Forensic findings must be traceable to original evidence; the agent cites `event_id`s and an examiner can open the raw line. |
| All times are stored as `timestamptz` in UTC. | Zeek writes epoch seconds (UTC), Suricata writes local ISO time with an offset (`+0200`). One clock is needed for a timeline. |
| Endpoints are always `orig_*` / `resp_*` (who started the connection / who answered). | Zeek already uses this. Suricata's `src`/`dest` describe the packet that triggered the alert, which may be the server's reply. |
| Common fields are real columns; tool-specific fields go in `attributes` (jsonb). | Rules and the agent filter on a few fields (time, IPs, ports, type). New log types must not need a migration. |
| Field names have no dots. | `id.orig_h` is awkward in SQL and JSON paths. `id.orig_h` becomes `orig_h`; a dotted name inside `attributes` becomes `a_b`. |
| Evidence is never modified. Lines that cannot be parsed are kept in `quarantine`, not dropped. | Chain of custody, and a run must not fail because of one bad line. |

---

## 2. Tables

```
cases ─┬─ evidence ── custody_log
       ├─ runs ──┬── events ── relationships (event ↔ event)
       │         └── quarantine
       └─ alerts ── (event_ids[])
```

### 2.1 `cases`

| Column | Type | Notes |
|---|---|---|
| case_id | uuid PK | |
| name | text | e.g. `Lab scenario 03 - beaconing` |
| description | text | |
| status | text | `open`, `processing`, `ready`, `closed` |
| created_by | text | Examiner name (no emails in the repo; real users come with auth later) |
| created_at | timestamptz | |

### 2.2 `evidence`

One uploaded file (a PCAP for now).

| Column | Type | Notes |
|---|---|---|
| evidence_id | uuid PK | |
| case_id | uuid FK → cases | |
| original_name | text | File name as uploaded |
| stored_path | text | Read-only path inside the evidence volume |
| size_bytes | bigint | |
| sha256 | char(64) | Computed at upload, checked again before every run |
| md5 | char(32) | Some reports still ask for it |
| media_type | text | `pcap`, `pcapng` |
| first_packet_at / last_packet_at | timestamptz | From `capinfos` |
| packet_count | bigint | |
| uploaded_at | timestamptz | |

### 2.3 `custody_log`

Append-only. Nothing is updated or deleted.

| Column | Type | Notes |
|---|---|---|
| custody_id | bigserial PK | |
| evidence_id | uuid FK → evidence | |
| action | text | `uploaded`, `hash_verified`, `hash_mismatch`, `read_by_run`, `exported` |
| actor | text | Examiner name or `system:<component>` |
| run_id | uuid null | When a tool read the file |
| sha256_seen | char(64) | Hash at the moment of the action |
| at | timestamptz | |
| note | text | |

### 2.4 `runs`

One tool execution on one evidence file.

| Column | Type | Notes |
|---|---|---|
| run_id | uuid PK | |
| case_id | uuid FK → cases | |
| evidence_id | uuid FK → evidence | |
| tool | text | `zeek`, `suricata`, `tshark`, `files` |
| tool_version | text | e.g. `9.0.2`, `8.0.9` (from the worker's manifest) |
| ruleset_version | text null | Suricata rules date / hash |
| command | text | Exact command line, for reproducibility |
| status | text | `queued`, `running`, `succeeded`, `failed`, `normalized` |
| started_at / finished_at | timestamptz | |
| exit_code | int | |
| output_dir | text | Where the raw tool files are kept |
| manifest | jsonb | Copy of `manifest.json` (section 4) |
| events_count / quarantined_count | int | Filled by the normalizer |
| error | text null | |

### 2.5 `events` (the common schema)

One row per log line that describes network activity (Zeek `conn`, `dns`, `http`, `ssl`,
`files`; Suricata `alert`, and later `flow`, `dns`, `http`, `tls`, `fileinfo`).

| Column | Type | Null | Notes |
|---|---|---|---|
| event_id | text PK | no | `evt_` + zero-padded sequence per case, e.g. `evt_000184` (same shape Ali's agent cites) |
| case_id | uuid FK | no | |
| run_id | uuid FK | no | Which tool run produced it |
| ts | timestamptz | no | UTC. Zeek `ts` (epoch) or Suricata `timestamp` (ISO + offset), converted |
| event_type | text | no | `conn`, `dns`, `http`, `tls`, `file`, `alert`, ... (Zeek `ssl` → `tls`) |
| tool | text | no | `zeek`, `suricata` (copied from the run so queries need no join) |
| orig_h | inet | yes | Originator IP. Null for events without an endpoint |
| orig_p | int | yes | |
| resp_h | inet | yes | Responder IP |
| resp_p | int | yes | |
| proto | text | yes | Lower case: `tcp`, `udp`, `icmp` |
| uid | text | yes | Zeek connection id, e.g. `C7SKelZBibGYFevBf` |
| fuid | text | yes | Zeek file id (files.log), e.g. `FRTdR93ha8VyDGihj3` |
| flow_id | bigint | yes | Suricata flow id. **Not** the same as `uid` |
| community_id | text | yes | `1:...` hash of the 5-tuple; the same value in Zeek and Suricata |
| attributes | jsonb | no | All other fields of the line, dots replaced (`{}` if none) |
| raw_ref | jsonb | no | `{"file": "conn.log", "line": 3}`; `file` is relative to the run's `output_dir`, `line` is 1-based |
| is_noise | boolean | no | `true` for an alert whose rule is on the team noise list (section 3, problem 9); `false` for every other event. Set by the normalizer, never by the model |

Indexes: `(case_id, ts)`, `(case_id, orig_h)`, `(case_id, resp_h)`, `(case_id, event_type)`,
`(case_id, uid)`, `(case_id, community_id)`, a partial index on `(case_id, ts) WHERE NOT is_noise`,
and a GIN index on `attributes`.

What goes in `attributes`, per type (examples from the samples, not a full list):

| event_type | Typical attributes |
|---|---|
| conn | `service`, `duration`, `orig_bytes`, `resp_bytes`, `conn_state`, `history`, `orig_pkts`, `resp_pkts`, `local_orig`, `local_resp` |
| dns | `query`, `qtype_name`, `rcode_name`, `answers[]`, `TTLs[]`, `rtt` |
| http | `method`, `host`, `uri`, `user_agent`, `status_code`, `request_body_len`, `response_body_len`, `resp_fuids[]`, `resp_mime_types[]` |
| tls | `version`, `cipher`, `server_name`, `established`, `resumed` |
| file | `source`, `mime_type`, `seen_bytes`, `md5`, `sha1`, `sha256`, `is_orig` |
| alert | `signature_id`, `signature`, `category`, `severity`, `action`, `gid`, `rev`, `app_proto`, `direction`, `src_ip`, `src_port`, `dest_ip`, `dest_port`, `flow` |

### 2.6 `relationships`

Links between two events. The timeline and the agent use these to move from an alert to the
connection, from a connection to its DNS lookup, and so on.

| Column | Type | Notes |
|---|---|---|
| relationship_id | bigserial PK | |
| case_id | uuid FK | |
| from_event_id / to_event_id | text FK → events | |
| link_kind | text | `exact` (same id) or `inferred` (rule-based guess) |
| reason | text | e.g. `same uid`, `same community_id`, `fuid in resp_fuids`, `dns answer = resp_h within 60 s` |
| confidence | real | 1.0 for `exact`, lower for `inferred` |

Exact links: same `uid`; same `community_id`; `files.fuid` listed in `http.resp_fuids`.
Inferred links: a DNS answer equals a later connection's `resp_h` (time window); same
5-tuple with `ts` within a tolerance when no `community_id` exists.

### 2.7 `alerts`

Findings from **our** detection rules (`backend/nff/rules/`). Suricata alerts are not stored
here: they are `events` with `event_type = 'alert'`, and our rules can use them as input.

| Column | Type | Notes |
|---|---|---|
| alert_id | uuid PK | |
| case_id | uuid FK | |
| rule_id | text | e.g. `NFF-BEACON-001` |
| rule_version | text | |
| title | text | |
| severity | text | `low`, `medium`, `high`, `critical` |
| host | inet | Main host the finding is about (input to scoring) |
| mitre_techniques | text[] | e.g. `{T1071.001}` |
| event_ids | text[] | Evidence for the finding; at least one |
| first_seen / last_seen | timestamptz | |
| details | jsonb | Rule-specific numbers (interval, jitter, bytes, ...) |
| created_at | timestamptz | |

### 2.8 `quarantine`

Lines a normalizer could not turn into an event.

| Column | Type | Notes |
|---|---|---|
| quarantine_id | bigserial PK | |
| case_id / run_id | uuid FK | |
| raw_ref | jsonb | `{"file": ..., "line": ...}` |
| raw_line | text | The line as read (truncated to 64 kB) |
| reason | text | e.g. `invalid JSON`, `missing ts`, `bad IP in id.resp_h` |
| at | timestamptz | |

---

## 3. Problems found in the week-1 samples, and how the schema handles them

| # | Problem (seen in `lab/samples/week1/`) | Handling |
|---|---|---|
| 1 | **Two time formats.** Zeek: `"ts": 1798198420.476935` (epoch, UTC). Suricata: `"timestamp": "2026-12-25T13:33:40.476935+0200"` (local time with offset). | Both converted to UTC `timestamptz`. Checked: both values above are `2026-12-25T11:33:40.476935Z`, the same DNS packet. Keep microseconds. |
| 2 | **Different endpoint names.** Zeek `id.orig_h/id.orig_p/id.resp_h/id.resp_p`; Suricata `src_ip/src_port/dest_ip/dest_port`. | Columns `orig_h/orig_p/resp_h/resp_p`. For Suricata, see problem 3. |
| 3 | **Suricata direction.** `src`/`dest` are the packet that matched, so for an alert on a server reply `src_ip` is the server. Real case in `alerts.json` line 39 (`GPL ATTACK_RESPONSE id check returned root`): `src_ip 172.17.0.2:80 → dest_ip 172.17.0.1:41526`, `direction: to_client`, while `flow` says the client `172.17.0.1:41526` started it. | Keep the original `src_ip/dest_ip/...` and `direction` in `attributes`. Fill `orig_*`/`resp_*` from `flow.src_ip/flow.dest_ip/...` (flow start side); if missing, use `src`/`dest` when `direction = to_server`, swapped when `to_client`; then confirm against the matching Zeek connection (same 5-tuple). |
| 4 | **`flow_id` is not `uid`.** Suricata `flow_id: 1203997506079544` and Zeek `uid: C7SKelZBibGYFevBf` are the same DNS connection, but the ids have nothing in common. | Store both. Link Zeek and Suricata with `community_id` (exact). Until it is enabled, link by 5-tuple + time window (inferred). |
| 5 | **No `community_id` in the samples.** Neither tool has it on by default. | **Action for Ahmed Ehab (task W2-15, this week):** Zeek `@load policy/protocols/conn/community-id-logging`; Suricata `community-id: true` in the `eve-log` section of `suricata.yaml`. The column stays nullable. |
| 6 | **Missing fields.** Zeek leaves out fields with no value (e.g. `service` absent on the `S0` connection to `10.255.255.1`; `ssl.log` has no `proto`). | Only `ts`, `event_type`, `tool` and `raw_ref` are required. Everything else is nullable or absent in `attributes`. Never fill guessed values. |
| 7 | **Dotted names.** `id.orig_h` etc. | Renamed as in section 1. Inside `attributes`, `a.b` → `a_b`. |
| 8 | **Lines that are not traffic.** `packet_filter.log` is Zeek's own capture filter. | Normalizer skips it on purpose (recorded in the run, not quarantined). |
| 9 | **Checksum alerts.** 41 of the 42 Suricata alerts are `SURICATA TCPv4/UDPv4 invalid checksum` (sid 2200074/2200075), caused by checksum offload on the capture VM, not by an attack. Only one (line 39) is the real test alert. | Stored as events like any alert, with `is_noise = true`. The noise list is a short file of Suricata SIDs kept in `backend/nff/rules/` (owner Ahmed Ehab), starting with 2200074 and 2200075. Agent tools hide noise by default and report how many they hid (`noise_hidden`); scoring and rules ignore it. **Action for Ahmed Ehab:** set `checksum-validation: none` for PCAP runs, or disable offload before capture. |
| 10 | **Zeek `ssl` vs Suricata `tls`.** | One `event_type`: `tls`. |

### Worked example (from the samples)

Zeek `dns.log` line 1 becomes:

```json
{
  "event_id": "evt_000002",
  "ts": "2026-12-25T11:33:40.476935Z",
  "event_type": "dns",
  "tool": "zeek",
  "orig_h": "192.168.152.131", "orig_p": 38579,
  "resp_h": "192.168.152.2",   "resp_p": 53,
  "proto": "udp",
  "uid": "C7SKelZBibGYFevBf",
  "fuid": null, "flow_id": null, "community_id": null,
  "attributes": {"query": "example.com", "qtype_name": "A", "rcode_name": "NOERROR",
                 "answers": ["172.66.147.243", "104.20.23.154"], "rtt": 0.015928, "...": "..."},
  "raw_ref": {"file": "dns.log", "line": 1}
}
```

The Suricata alert on the same packet (`flow_id 1203997506079544`, `direction: to_server`) gets
the same `ts`, `orig_*` and `resp_*`, and an `inferred` relationship to this event with reason
`same 5-tuple, Δt = 0 s` (it becomes `exact` once `community_id` is on).

---

## 4. Worker / normalizer contract

The orchestrator runs each tool in its own container (worker), then a normalizer turns that
tool's files into `events`. The two only meet through the output directory.

```
Worker   input : evidence path (read-only), case_id, run_id, output directory
         output: tool files in the output directory + manifest.json

Normalizer input : output directory (with manifest.json), case_id, run_id
           output: events, each with raw_ref {file, line}
                   a line that cannot be parsed goes to quarantine; the run continues
```

### 4.1 Worker rules

- Mount the evidence **read-only**. Before running, compare its SHA-256 with `evidence.sha256`;
  on mismatch, write `hash_mismatch` to `custody_log` and stop.
- Write only inside the output directory.
- Output is JSON lines (Zeek `LogAscii::use_json=T`; Suricata `eve.json`).
- Exit code 0 on success. A non-zero exit still writes `manifest.json` with what is known.
- Write `manifest.json` last:

```json
{
  "tool": "zeek",
  "tool_version": "9.0.2",
  "image": "zeek/zeek:lts",
  "command": "zeek -C -r /evidence/week1_lab.pcap LogAscii::use_json=T",
  "evidence_sha256": "915632990400f1677ab13b7abe961979bc81e13079a4aaa314d37e6561003ccf",
  "started_at": "2026-12-25T11:40:02Z",
  "finished_at": "2026-12-25T11:40:04Z",
  "exit_code": 0,
  "outputs": [
    {"file": "conn.log", "sha256": "...", "lines": 9},
    {"file": "dns.log",  "sha256": "...", "lines": 4}
  ]
}
```

### 4.2 Normalizer rules

- One normalizer per tool: `backend/nff/normalization/zeek.py`, `suricata.py`, ...
- Interface (Python):

```python
def parse(output_dir: Path, case_id: UUID, run_id: UUID) -> Iterator[Event | Quarantined]:
    ...
```

- Read the files listed in `manifest.json` only, and check each file's `sha256` and `lines`
  first (a changed file means the run is not trusted).
- `raw_ref.line` is the 1-based line number in that file; JSON lines have one record per line,
  so it points to exactly one record.
- A bad line → `Quarantined(raw_ref, raw_line, reason)`; keep going.
- Never change the tool files. Pure function of the input: running it twice gives the same events.
- Event ids are given when rows are inserted (sequence per case), not by the normalizer.

### 4.3 Tests (week 3)

- Golden files: normalize `lab/samples/week1/` and compare with a committed expected output.
- The two timestamps in problem 1 must give the same UTC value.
- A broken line in a copy of `conn.log` must end in `quarantine`, and the other lines still load.

---

## 5. How the agent tools use this (for Ali)

Ali's prototype (`experiments/week2_real_samples/events.json`) and tool spec v0
(`docs/agent-tools.md`) use other names. With this schema:

| Prototype / spec v0 field | Schema field |
|---|---|
| `event_id` | `event_id` (same format, created once at insert and stored, so citations never change) |
| `ts` | `ts` (UTC; API answers end in `Z`) |
| `type` | `event_type` (`conn`, `dns`, `http`, `file`, `tls`, `alert`) |
| `ssl` | `tls` |
| `src_ip` / `src_port` | `orig_h` / `orig_p` (always the side that started the connection) |
| `dst_ip` / `dst_port` | `resp_h` / `resp_p` |
| alert `src_ip` / `dst_ip` | `orig_*` / `resp_*` taken from the flow (problem 3); the packet's `src_ip`, `dest_ip` stay in `attributes` |
| `is_noise` | `is_noise` (column) |
| `uid`, `fuid`, `proto` | columns of the same name |
| `query`, `answers`, `rtt`, `TTLs`, `method`, `host`, `uri`, `status_code`, `resp_fuids`, `mime_type`, `seen_bytes`, `missing_bytes`, `sha256`, `server_name`, `signature_id`, `signature`, `rev`, `category`, `severity`, ... | inside `attributes` (all fields of the line are kept, so nothing is dropped) |

Answers to the questions in `docs/agent-tools.md` section 9:

1. **Stable IDs:** yes. The backend creates each `event_id` once when the event is inserted.
2. **Noise:** a SID list owned by Ahmed Ehab, stored as `is_noise` on the event.
3. **File direction:** `orig_h` is always the client that opened the connection, also for files.
4. **Community ID:** yes, `community_id` is a column (problem 5).
5. **DNS link window:** an `inferred` link up to 60 s after the DNS reply, or the answer's TTL if
   that is longer; the window is a setting we tune on lab data.

`search_events(host_ip, event_type)` matches `orig_h = host_ip OR resp_h = host_ip`.
The tool answer should return the common columns plus `attributes`, and never `raw_ref` paths
outside the case.

---

## 6. Open questions (for review)

1. Keep Suricata `flow` and `dns`/`http` event types too, or only `alert` (Zeek already gives
   the protocol detail)? Draft: only `alert` in the MVP.
2. `event_id` as text `evt_000184` (readable for the agent and examiner) vs. bigint. Draft: text.
3. Partition `events` by case when cases get large? Not needed for lab-size cases.
