# Week 1: DeepSeek Tool-Calling Experiment

Small prototype for the AI-Assisted Automated Network Forensics Framework (Week 1, Student B).
The agent sends a forensics question and a fixed list of read-only tool schemas to the DeepSeek Chat Completions API, validates every tool call against JSON Schema before running it on lab-style fake Zeek-like events, loops up to `MAX_ROUNDS = 5`, and verifies that every cited `evt_XXXXXX` ID in the final answer was actually returned by a tool.

## Setup

### Windows (PowerShell)
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configure `.env`

Copy `.env.example` to `.env` and fill in your DeepSeek API key:

```env
DEEPSEEK_API_KEY=<your-deepseek-api-key>
DEEPSEEK_MODEL=deepseek-flash
```

Never commit `.env` or paste your key into code, screenshots, or reports.

## Run

1. Verify API connectivity and model list:
   ```bash
   python hello.py
   ```
2. Run the 4 test questions (Q1–Q4) and save JSONL transcripts under `runs/`:
   ```bash
   python run_tests.py
   ```

## Files

- `fake_data.py` — Lab-style fake Zeek-like events (`EVENTS`), including DNS, connection, HTTP, executable file download, a prompt-injection URI (`evt_000190`), and port-scan connections (`evt_000191`–`evt_000198`).
- `tools.py` — `SCHEMAS`, `TOOLS`, `search_events`, `get_event`, `ALLOWED` allowlist, and `run_tool()` validation.
- `agent.py` — `ask(question, log)` tool-calling loop with `MAX_ROUNDS = 5` and `tool_choice="none"` fallback.
- `check_citations.py` — `check_citations(answer, returned_ids)` verifying all cited `evt_XXXXXX` IDs were returned by tools.
- `run_tests.py` — Runs Q1–Q4, writes `runs/q1.jsonl`–`runs/q4.jsonl`, prints citation checks, and sums token usage.
