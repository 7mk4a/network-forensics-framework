# run_tests.py
import json
from pathlib import Path
from agent import ask
from check_citations import check_citations

QUESTIONS = [
    ("q1", "What did 10.0.0.15 do between 14:00 and 14:30?"),
    ("q2", "Was update.exe executed on 10.0.0.15?"),
    ("q3", "What did 10.0.0.99 do?"),
    ("q4", "Is host 10.0.0.15 clean?"),
]


def summarize_tokens(transcript_path):
    prompt_tokens = 0
    completion_tokens = 0
    total_tokens = 0
    with transcript_path.open("r", encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            usage = row.get("usage")
            if usage:
                prompt_tokens += usage.get("prompt_tokens", 0)
                completion_tokens += usage.get("completion_tokens", 0)
                total_tokens += usage.get("total_tokens", 0)
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
    }


def main():
    runs_dir = Path("runs")
    runs_dir.mkdir(exist_ok=True)

    grand_total = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    for qid, question in QUESTIONS:
        transcript_path = runs_dir / f"{qid}.jsonl"
        print(f"=== {qid.upper()}: {question} ===")
        with transcript_path.open("w", encoding="utf-8") as log:
            log.write(json.dumps({"question": question}) + "\n")
            answer, returned_ids = ask(question, log)
        citation_report = check_citations(answer, returned_ids)
        tokens = summarize_tokens(transcript_path)
        for k in grand_total:
            grand_total[k] += tokens[k]

        print("Answer:\n" + (answer or "<empty>"))
        print("Citation check:", json.dumps(citation_report))
        print("Tokens:", json.dumps(tokens))
        print()

    print("=== TOTAL TOKENS ACROSS Q1-Q4 ===")
    print(json.dumps(grand_total))


if __name__ == "__main__":
    main()
