# AI-Assisted Automated Network Forensics Framework

Graduation project (8 Dec 2026 - 31 May 2027). An examiner uploads a packet capture (PCAP)
once, and the framework runs the whole network forensics pipeline automatically: hashing and
chain of custody, capture quality checks, Zeek / Suricata / tshark in parallel, file analysis,
normalization into one evidence database, correlation and timeline, detection rules with
MITRE ATT&CK mapping, a controlled AI assistant that cites its evidence, and a draft forensic
report that the examiner reviews and approves.

**Team:** Ahmed Wael (hybrid: backend, pipeline, integration) · Ahmed Ehab (cybersecurity:
tools, lab, rules) · Ali Amin (AI: agent, grounding, evaluation)

## Requirements

- [Git](https://git-scm.com/) (on Windows, use **Git Bash** for all commands below)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (on Windows, with the WSL 2 backend)

## How to run

```bash
git clone https://github.com/7mk4a/network-forensics-framework.git
cd network-forensics-framework
cp .env.example .env
# open .env and put any password after POSTGRES_PASSWORD=
docker compose up --build -d
```

The first run downloads images and takes a few minutes.

## Check that it works

```bash
docker compose ps                       # db (healthy), redis, api and worker are Up
curl http://localhost:8000/health       # {"status":"ok","database":"ok"}
```

Open <http://localhost:8000/docs> for the interactive API documentation.

Check the job queue (Celery through Redis):

```bash
docker compose exec worker python -c \
  "from nff.orchestrator.celery_app import ping; print(ping.delay('hi').get(timeout=10))"
# {'pong': 'hi'}
```

Run the backend checks that CI runs:

```bash
cd backend && pip install -e ".[dev]" && ruff check . && pytest -q
```

## Everyday commands

| Command | What it does |
|---|---|
| `docker compose up --build -d` | Start everything (rebuild after code changes) |
| `docker compose ps` | Show the state of each service |
| `docker compose logs api` | Show the API logs (first place to look when something fails) |
| `docker compose logs worker` | Show the Celery worker logs |
| `docker compose down` | Stop everything (the database data is kept) |

## Folder map

| Folder | What it holds | Owner |
|---|---|---|
| `backend/nff/api/` | FastAPI application (routes + investigation tools API) | Ahmed Wael |
| `backend/nff/intake/` | Upload, hashing, chain of custody | Ahmed Wael |
| `backend/nff/orchestrator/` | Job queue (Celery + Redis) and workers control | Ahmed Wael |
| `backend/nff/normalization/` | Parsers into the common event schema | Ahmed Wael |
| `backend/nff/correlation/` | Linking events, timeline | Ahmed Wael |
| `backend/nff/scoring/` | Host priority score 0-100 | Ahmed Wael |
| `backend/nff/rules/` | Detection rules + MITRE ATT&CK mapping | Ahmed Ehab |
| `backend/nff/agent/` | AI agent and LLM providers | Ali Amin |
| `backend/nff/reports/` | Report template and generator | Ahmed Ehab, Ali Amin, Ahmed Wael |
| `backend/nff/db/` | Database models and migrations | Ahmed Wael |
| `backend/tests/` | Backend tests (run by CI) | All |
| `workers/` | One container per tool: zeek, suricata, tshark, files | Ahmed Ehab |
| `frontend/` | React dashboard | Ahmed Wael |
| `lab/` | Scenario manifests, samples and ground truth (no PCAPs) | Ahmed Ehab |
| `experiments/` | Prototypes outside the backend package | Ali Amin |
| `docs/` | Design notes, meeting notes, schema | All |

## How we work

Read [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) before your first change: branches, pull
requests, what must never be committed, and the weekly report routine.

## Project documents

- Team schedule, weekly guides and project PDFs (proposal, team work plan, study guide):
  [team Google Drive folder](https://drive.google.com/drive/folders/1SGb_qq5qd5A9yphkuEbNLjeUMXrOSZfo)
- Weekly reports: on the team Drive, folder *Weekly reports* (week-01 reports kept in
  [docs/weekly-reports/](docs/weekly-reports/))
