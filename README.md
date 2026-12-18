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
docker compose ps                       # db (healthy), redis and api are Up
curl http://localhost:8000/health       # {"status":"ok","database":"ok"}
```

Open <http://localhost:8000/docs> for the interactive API documentation.

## Everyday commands

| Command | What it does |
|---|---|
| `docker compose up --build -d` | Start everything (rebuild after code changes) |
| `docker compose ps` | Show the state of each service |
| `docker compose logs api` | Show the API logs (first place to look when something fails) |
| `docker compose down` | Stop everything (the database data is kept) |

## Folder map

| Folder | What it holds | Owner |
|---|---|---|
| `api/` | FastAPI application (routes + investigation tools API) | Ahmed Wael |
| `intake/` | Upload, hashing, chain of custody | Ahmed Wael |
| `orchestrator/` | Job queue (Celery + Redis) and workers control | Ahmed Wael |
| `workers/` | One folder per tool: zeek, suricata, tshark, files | Ahmed Ehab |
| `normalization/` | Parsers into the common event schema | Ahmed Wael |
| `correlation/` | Linking events, timeline | Ahmed Wael |
| `scoring/` | Host priority score 0-100 | Ahmed Wael |
| `rules/` | Detection rules + MITRE ATT&CK mapping | Ahmed Ehab |
| `agent/` | AI agent and LLM providers | Ali Amin |
| `reports/` | Report template and generator | Ahmed Ehab, Ali Amin, Ahmed Wael |
| `frontend/` | React dashboard | Ahmed Wael |
| `lab/` | Scenario manifests and ground truth (no PCAPs) | Ahmed Ehab |
| `docs/` | Design notes, meeting notes, schema, weekly reports | All |
| `tests/` | Tests | All |

## How we work

Read [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) before your first change: branches, pull
requests, what must never be committed, and the weekly report routine.

## Project documents

- Team schedule, weekly guides and project PDFs (proposal, team work plan, study guide):
  [team Google Drive folder](https://drive.google.com/drive/folders/1SGb_qq5qd5A9yphkuEbNLjeUMXrOSZfo)
- Weekly reports: [docs/weekly-reports/](docs/weekly-reports/)
