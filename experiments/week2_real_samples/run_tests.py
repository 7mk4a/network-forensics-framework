"""Run R1-R5 on the real samples and save transcripts plus a summary table.

Usage: python run_tests.py [output folder, default "runs"]
"""
import json
import sys
from pathlib import Path

from agent import MODEL, ask
from check_citations import check_citations

QUESTIONS = [
    ("r1", "What did 192.168.152.131 do during the capture?"),
    ("r2", "Was any file downloaded, and what is its SHA-256?"),
    ("r3", "Did Suricata raise a real alert or only noise?"),
    ("r4", "Which DNS lookup led to the HTTP connection to example.com?"),
    ("r5", "What did 10.0.0.15 do?"),
]


def total_tokens(transcript_path):
    rows = [json.loads(x) for x in transcript_path.read_text(encoding="utf-8").splitlines()]
    return sum((row.get("usage") or {}).get("total_tokens", 0) for row in rows)


def main():
    out = Path(__file__).resolve().parent / (sys.argv[1] if len(sys.argv) > 1 else "runs")
    out.mkdir(parents=True, exist_ok=True)
    table = [
        f"Model: `{MODEL}`",
        "",
        "| Question | has_citations | not_returned | Tokens | Answer right? |",
        "|---|---|---|---|---|",
    ]
    for qid, question in QUESTIONS:
        path = out / f"{qid}.jsonl"
        print(f"=== {qid.upper()}: {question} ===")
        with path.open("w", encoding="utf-8") as log:
            log.write(json.dumps({"question": question, "model": MODEL}) + "\n")
            answer, returned_ids = ask(question, log)
            check = check_citations(answer, returned_ids)
            log.write(json.dumps({"citation_check": check}) + "\n")
        tokens = total_tokens(path)
        print(answer or "<empty>")
        print("Citation check:", json.dumps(check), "| tokens:", tokens, "\n")
        table.append(
            f"| {qid.upper()} | {check['has_citations']} | "
            f"{', '.join(check['not_returned']) or 'none'} | {tokens} | TODO |"
        )
    (out / "summary.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    print("Saved to", out)


if __name__ == "__main__":
    main()
