# Week 2: the agent on the real samples

The week-1 agent, now reading Ahmed Ehab's Zeek and Suricata samples instead of 13 fake events.

`agent.py`, `tools.py` and `check_citations.py` are unchanged copies of the week-1 files. What is new:

- `convert_samples.py` reads the five Zeek logs and `alerts.json` from `lab/samples/week1/` and writes `events.json`.
- `events.json` holds 60 events: 9 conn, 4 dns, 2 http, 2 file, 1 ssl, 42 alert.
- `fake_data.py` keeps its name so `tools.py` does not change, but loads `events.json`.
- `run_tests.py` asks R1-R5, checks the citations, and saves transcripts and `summary.md`.

## Run

Set up Python and `.env` as in the week-1 README, then from this folder:

```powershell
python convert_samples.py
python run_tests.py
```

**Raise the Ollama context first.** Its default can be only 4096 tokens, and one host search here returns 7,000 to 15,000 characters. A prompt that is too long is cut without an error. Set the context length to 16384 in the Ollama app settings, or quit Ollama and start it like this:

```powershell
$env:OLLAMA_CONTEXT_LENGTH = "16384"; ollama serve
```

`ollama ps` shows the value in use while the model is loaded.

To compare a second model, set `LLM_MODEL=qwen2.5:7b` and save to another folder:

```powershell
python run_tests.py runs_qwen7b
```

## What a correct answer contains

Use this to fill in the "Answer right?" column of `summary.md`.

| # | Correct answer | Event IDs |
|---|---|---|
| R1 | DNS lookups for example.com and example.org | `evt_000010` to `evt_000013` |
| | HTTP GET to example.com, status 200 | `evt_000014` (conn `evt_000008`) |
| | HTTPS to example.org | `evt_000018` (conn `evt_000007`) |
| | Connection to 10.255.255.1:80 with no reply (`S0`) | `evt_000001` |
| | End of an older connection to 104.18.43.178:443 | `evt_000009` |
| R2 | text/html page from example.com, sha256 `25ddf2c8...a62e484` | `evt_000016` |
| | text/plain test page from 172.17.0.2, sha256 `5ef391d8...7b3a57` | `evt_000017` |
| R3 | One real alert, SID 2100498. The other 41 are checksum noise | `evt_000057` |
| R4 | The A lookup that returned 172.66.147.243. The link is inferred from IP and time | `evt_000010`, `evt_000008` |
| R5 | No events for this host. No citation is expected | none |

## What the real data showed about the week-1 tools

- **R2 and R3 name no host, but `search_events` requires `host_ip`.** The model has to guess an IP.
- **The tools cannot filter on `alert` or `ssl`.** These types are not in the `event_type` list.
- **Most alerts are noise.** For 192.168.152.131, 29 of 44 events are checksum alerts. The default limit of 20 returns all 15 Zeek events plus 5 noise alerts.
- **A value that is not an IP gives an empty result, not an error.** Searching for `example.com` looks like "no evidence".
- **Nothing links events.** R4 needs `related_events`.

`docs/agent-tools.md` proposes a fix for each of these.

## Where the mapping was unclear

- **`files.log` type:** the log is called `files`, but the week-1 tools know the type `file`. The converter uses `file`; otherwise a search for files would find nothing.
- **Direction of a file:** here `src_ip` is the client that opened the connection, as in Zeek. In the week-1 fake data it was the server that sent the file.
- **Direction of an alert:** `src_ip` is the sender of the matching packet, so it can be the server.
- **Alerts have no `uid`:** they can be linked to a connection only by IPs, ports and time.
- **Event IDs depend on reading order:** adding a log file would change them and break old citations.
- **Dropped fields that will be needed:** DNS `rtt` and `TTLs`, `missing_bytes` for files, and `rev` and `category` for alerts.
