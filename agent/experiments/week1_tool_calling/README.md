# Week 1: Tool-Calling Experiment (Ollama `qwen2.5:3b` / DeepSeek-Compatible)

Small prototype for the AI-Assisted Automated Network Forensics Framework (Week 1, Student B).
The agent sends a forensics question and a fixed list of read-only tool schemas to an OpenAI-compatible Chat Completions API, validates every tool call against JSON Schema before running it on lab-style fake Zeek-like events, loops up to `MAX_ROUNDS = 5`, and verifies that every cited `evt_XXXXXX` ID in the final answer was actually returned by a tool.

> **Note on the recorded transcripts (`runs/q1.jsonl`–`q4.jsonl`):**
> The runs in `runs/` were executed locally using **Ollama (`qwen2.5:3b`)** via `LLM_BASE_URL=http://localhost:11434/v1` because the DeepSeek cloud API requires paid credits. The same code also works against DeepSeek when `LLM_BASE_URL` is left unset (defaults to `https://api.deepseek.com`).

## Setup

### 1. Python Environment

#### Windows (PowerShell)
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

#### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Local Ollama Setup (to reproduce the `runs/` transcripts)

1. Install Ollama from <https://ollama.com>.
2. Pull the model used in the recorded runs:
   ```bash
   ollama pull qwen2.5:3b
   ```
3. Start the local Ollama server (if not already running):
   ```bash
   ollama serve
   ```

### 3. Configure `.env`

Copy `.env.example` from the repository root (or create `.env` in this folder) and set:

**Option A — Local Ollama (used for `runs/q1.jsonl`–`q4.jsonl`):**
```env
DEEPSEEK_API_KEY=ollama
DEEPSEEK_MODEL=qwen2.5:3b
LLM_BASE_URL=http://localhost:11434/v1
```

**Option B — DeepSeek Cloud API (requires paid balance):**
```env
DEEPSEEK_API_KEY=<your-deepseek-api-key>
DEEPSEEK_MODEL=deepseek-flash
LLM_BASE_URL=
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

- `hello.py` — Lists available models and runs the initial single-sentence PCAP test.
- `fake_data.py` — Lab-style fake Zeek-like events (`EVENTS`), including DNS, connection, HTTP, executable file download, a prompt-injection URI (`evt_000190`), and port-scan connections (`evt_000191`–`evt_000198`).
- `tools.py` — `SCHEMAS`, `TOOLS`, `search_events`, `get_event`, `ALLOWED` allowlist, and `run_tool()` validation.
- `agent.py` — `ask(question, log)` tool-calling loop with `MAX_ROUNDS = 5` and `tool_choice="none"` fallback.
- `check_citations.py` — `check_citations(answer, returned_ids)` verifying all cited `evt_XXXXXX` IDs were returned by tools.
- `run_tests.py` — Runs Q1–Q4, writes `runs/q1.jsonl`–`runs/q4.jsonl`, prints citation checks, and sums token usage.
