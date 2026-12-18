# How we work

## Branches
- `main` always works. Nobody pushes to `main` directly.
- One branch per task, named by type:
  - `feature/<short-name>`  new work      e.g. `feature/zeek-worker`
  - `fix/<short-name>`      bug fix       e.g. `fix/health-db-timeout`
  - `docs/<short-name>`     docs only     e.g. `docs/week-02-report`

## Pull requests
- Every change goes into `main` through a pull request (PR).
- Ahmed Wael reviews and approves every PR before it is merged.
- Keep PRs small: one task per PR, easy to review in 15 minutes.
- The PR description says: what changed, how to test it, and which task it closes.
- Before opening a PR: it runs on your machine with `docker compose up --build`.

## Commits
- Short message in English that says what changed:
  `Add Zeek conn.log normalizer`, not `update` or `fix stuff`.

## Never commit
- Secrets: `.env`, API keys, passwords, tokens. Use `.env.example` with empty values.
- PCAP files (`*.pcap`, `*.pcapng`): too big and may hold personal data. Share them on the team Drive.
- Voice notes and large binaries.
- If a secret is pushed by mistake: revoke it first (create a new key), then tell Ahmed Wael.

## Weekly routine
- Every Thursday before the checkpoint, everyone sends:
  1. A written report: copy `docs/weekly-reports/TEMPLATE.md` to
     `docs/weekly-reports/week-NN/<your-name>.md` and fill it in.
  2. A 3-5 minute voice note on WhatsApp to Ahmed Wael explaining what you did and why.
- Checkpoint: each person shows their work live (not screenshots).
- Tasks and status live in the team Google Sheet and the GitHub Projects board.
