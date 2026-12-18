# Week 1 report: Ali Amin
Dates: 18-24 Dec 2026

## 1. Planned tasks (copy from my guide)
- Day 1 (Fri 18): Kick-off meeting, send GitHub username, Python 3.12+ virtual environment, read Study Guide 1.9 and 2.4.
- Day 2 (Sat 19): Read DeepSeek Tool Calls guide, create API key, store in `.env`, make first plain chat call.
- Day 3 (Sun 20): Fake evidence data + two tools + JSON schemas; one round of tool calling.
- Day 4 (Mon 21): Full agent loop: several calls, limits, unknown tool, bad arguments, transcript logging.
- Day 5 (Tue 22): Citation check and the four test questions, including prompt injection. Read Study Guide 1.1–1.10.
- Day 6 (Wed 23): Clone the repo and run the Docker stack. Open pull request with code and notes.
- Day 7 (Thu 24): Write weekly report and record voice note. Prepare 5-minute live demo. Team checkpoint.

## 2. What I finished
- Python 3.13 virtual environment and dependencies (`openai`, `python-dotenv`, `jsonschema`) -> `requirements.txt`
- Fake Zeek-like dataset with DNS, conn, HTTP, file download, prompt-injection URI, and port scan -> `agent/experiments/week1_tool_calling/fake_data.py`
- Read-only tool allowlist (`search_events`, `get_event`) with JSON Schema validation -> `agent/experiments/week1_tool_calling/tools.py`
- Tool-calling agent loop with `MAX_ROUNDS = 5`, `tool_choice="none"` fallback, and JSONL logging -> `agent/experiments/week1_tool_calling/agent.py`
- Citation validator and Q1–Q4 test runner -> `agent/experiments/week1_tool_calling/check_citations.py`, `run_tests.py`
- Tool-calling notes and draft 6-tool list -> `docs/notes/llm-tool-calling-notes.md`

## 3. Deliverables checklist (done / partly / not done, with reason)
- LLM endpoint working from `.env`; first chat call; model confirmed: **done** (configured via local Ollama `qwen2.5:3b` at `http://localhost:11434/v1` because DeepSeek API requires paid balance; `hello.py` succeeded with 61 tokens).
- `fake_data.py`, `tools.py`, `agent.py`, `check_citations.py`, `run_tests.py`: **done**.
- `README.md` and `requirements.txt`: **done**.
- Transcripts of Q1–Q4 (`runs/q1.jsonl`–`q4.jsonl`): **done** (`runs/q1.jsonl`–`runs/q4.jsonl`, 6614 total tokens).
- `docs/notes/llm-tool-calling-notes.md`: **done** (includes live test results, citation failures, schema self-correction, token counts, and 6-tool draft list).
- `.env.example` updated with empty `DEEPSEEK_API_KEY` and `DEEPSEEK_MODEL`: **done**.
- Pull request opened and reviewed by Ahmed Wael: **partly** (PR opened on `feature/week1-tool-calling`; addressing review feedback before merge).
- Repository cloned and Docker stack running (`/health` returns ok): **done** (`http://localhost:8000/health` returned `{"status":"ok","database":"ok"}`).
- Weekly report + voice note: **partly** (report updated; voice note to be recorded).

## 4. Problems I hit and how I solved them
- DeepSeek API requires paid credits (`401` on placeholder key), so I configured `LLM_BASE_URL=http://localhost:11434/v1` with local Ollama (`qwen2.5:3b`).
- On Q4, the model initially sent `limit: 100` (violating `maximum: 50` in `SCHEMAS`), which `run_tool()` caught and returned as a tool error; the model self-corrected to `limit: 50`.
- `qwen2.5:3b` omitted `[evt_XXXXXX]` citations on Q1 and Q4 (`has_citations: false`) and overclaimed execution on Q2 (`evt_000187` only shows transfer), which I documented in `llm-tool-calling-notes.md`.

## 5. What still blocks me (and who can help)
- Nothing blocks local development; only pushing `feature/week1-tool-calling` to open the PR and sending the WhatsApp voice note remain.

## 6. What I learned (bullets, in my own words)
- The LLM never executes tools directly; it only outputs a requested tool name and JSON arguments, and our code decides whether to allow, validate, and run it.
- Every tool response must carry the exact `tool_call_id` of the request it answers.
- Returning validation/unknown-tool errors as tool results lets the model self-correct without crashing the agent loop.
- Limiting rounds (`MAX_ROUNDS = 5`) plus a final `tool_choice="none"` call guarantees the loop always terminates.
- Regex citation checking catches fabricated `evt_XXXXXX` IDs not returned by tools, though it cannot verify whether a real returned ID actually supports the specific claim made in that sentence.
- Network data (URIs, domains, file names) must be treated as untrusted data to defend against prompt injection.

## 7. Hours spent per day
- Fri 18 Dec: 2.5 h (kick-off, Python 3.13 venv setup, Study Guide 1.9 & 2.4)
- Sat 19 Dec: 2.0 h (OpenAI-compatible client setup, local Ollama `qwen2.5:3b` config, `hello.py`)
- Sun 20 Dec: 2.5 h (`fake_data.py`, `tools.py` schemas & allowlist)
- Mon 21 Dec: 2.5 h (`agent.py` tool-calling loop, limits, JSONL transcript logging)
- Tue 22 Dec: 2.0 h (`check_citations.py`, `run_tests.py`, Q1–Q4 runs & failure analysis, Study Guide 1.1–1.10)
- Wed 23 Dec: 1.5 h (repo clone, Docker Compose stack verification, PR & notes)
- Thu 24 Dec: 1.0 h (PR review fixes, weekly report, voice note & demo prep)
- **Total:** 14.0 h

## 8. Plan for next week
- Discuss the 6-tool draft (`search_events`, `get_event`, `related_events`, `timeline`, `explain_alert`, `get_score`) with Ahmed Ehab and Ahmed Wael.
- Expand tool schemas and evaluation cases based on Week 2 guidance.

## 9. Questions for the team
- Which model name should we standardize on in `.env.example` (`deepseek-flash` or another current model from `client.models.list()`)?
