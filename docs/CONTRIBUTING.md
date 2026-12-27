# How we work

## Branches
- `main` always works. Nobody pushes to `main` directly.
- One branch per task, named by type:
  - `feature/<short-name>`  new work      e.g. `feature/zeek-worker`
  - `fix/<short-name>`      bug fix       e.g. `fix/health-db-timeout`
  - `docs/<short-name>`     docs only     e.g. `docs/week-02-report`

## Pull requests
- Every change goes into `main` through a pull request (PR), including Ahmed Wael's own.
- Ahmed Wael reviews and approves every PR before it is merged.
- CI (GitHub Actions: ruff, pytest, docker compose build) must be green before merge.
- Fill in the PR template: what changed, how to test it, and the task ID from the team Sheet.
- Keep PRs small: one task per PR, easy to review in 15 minutes.
- Before opening a PR: it runs on your machine with `docker compose up --build`.

## Commits
- Short message in English that says what changed:
  `Add Zeek conn.log normalizer`, not `update` or `fix stuff`.

## Never commit
- Secrets: `.env`, API keys, passwords, tokens. Use `.env.example` with empty values.
- PCAP files (`*.pcap`, `*.pcapng`): too big and may hold personal data. Share them on the team Drive.
- Voice notes and large binaries.
- If a secret is pushed by mistake: revoke it first (create a new key), then tell Ahmed Wael.

## Where the code lives
- `backend/nff/`: one Python package for all backend code (api, intake, orchestrator,
  normalization, correlation, scoring, rules, agent, reports, db), built into one image.
- `backend/tests/`: tests run by CI.
- `workers/`: one container per tool (Zeek, Suricata, tshark).
- `experiments/`: prototypes outside the package.
- After a teammate's PR is merged: `git checkout main && git pull` before starting new work.

## Weekly routine
- Friday: weekly meeting.
- Every Thursday before the checkpoint, everyone sends:
  1. A written report on the team Google Drive, folder *Weekly reports*: copy the template
     (File > Make a copy), name it `Week NN - Your Name` and fill the four sections:
     planned tasks, what I finished and how, checklist, what I need from my team next week.
  2. A 3-5 minute voice note on WhatsApp to Ahmed Wael explaining what you did and why.
- Checkpoint: each person shows their work live (not screenshots).
- Tasks and status live in the Tasks tab of the team Google Sheet.
