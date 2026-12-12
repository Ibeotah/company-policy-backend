### `eval/run_eval.py`
# **Job:** Two modes. Without flags, it sends the 15 questions to `/ask` and writes `results.csv` with `outcome` and `notes` left blank. With `--summarize`, it counts the outcomes after you review them by hand.
# **Example:** After you set row 3 to `outcome=incorrect` and write a note, `--summarize` counts it under failures.


"""Sends the test questions to POST /ask and writes eval/results.csv.


  python -m eval.run_eval              collect answers (outcome and notes stay blank)
  python -m eval.run_eval --summarize  count outcomes after manual review
"""
import argparse
import csv
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path


import httpx
from dotenv import load_dotenv


EVAL_DIR = Path(__file__).resolve().parent
QUESTIONS_FILE = EVAL_DIR / "test_questions.csv"
RESULTS_FILE = EVAL_DIR / "results.csv"
RAW_FILE = EVAL_DIR / "raw_responses.json"



PAUSE_SECONDS = 0


RESULT_COLUMNS = ["id", "question", "answered", "answer", "citations", "outcome", "notes"]
VALID_OUTCOMES = {
    "correct",
    "partially_correct",
    "incorrect",
    "correct_refusal",
    "wrong_refusal",
    "missed_refusal",
}
GOOD_OUTCOMES = {"correct", "correct_refusal"}
FAILURE_OUTCOMES = VALID_OUTCOMES - GOOD_OUTCOMES



def read_questions() -> list[dict]:
    with QUESTIONS_FILE.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))



def result_row(question: dict, status: int, body: dict) -> dict:
    if status == 200:
        citations = ";".join(f"{c['doc_id']}#{c['section']}" for c in body["citations"])
        return {
            "id": question["id"],
            "question": question["question"],
            "answered": "true" if body["answered"] else "false",
            "answer": body["answer"],
            "citations": citations,
            "outcome": "",
            "notes": "",
        }
    return {
        "id": question["id"],
        "question": question["question"],
        "answered": "",
        "answer": "",
        "citations": "",
        "outcome": "",
        "notes": f"HTTP {status}: {body.get('error', '')}. Set outcome by hand.",
    }



def collect(base_url: str, force: bool) -> None:
    if RESULTS_FILE.exists() and not force:
        sys.exit("eval/results.csv already exists. Use --force to overwrite it, or --summarize to count it.")


    questions = read_questions()
    rows: list[dict] = []
    raw: list[dict] = []


    with httpx.Client(timeout=70) as client:
        try:
            client.get(f"{base_url}/health").raise_for_status()
        except httpx.HTTPError:
            sys.exit(f"The service is not reachable at {base_url}. Start it with: python -m app.main")


        for index, question in enumerate(questions):
            print(f"[{question['id']}] {question['question']}")
            response = client.post(f"{base_url}/ask", json={"question": question["question"]})
            if response.headers.get("content-type", "").startswith("application/json"):
                body = response.json()
            else:
                body = {"error": response.text}
            top_score = response.headers.get("X-Top-Score", "")


            raw.append({
                "id": question["id"],
                "http_status": response.status_code,
                "top_score": top_score,
                "body": body,
            })
            rows.append(result_row(question, response.status_code, body))


            # Pause before the next question, but not after the last one.
            if index < len(questions) - 1:
                print(f"  waiting {PAUSE_SECONDS} seconds before the next question...")
                time.sleep(PAUSE_SECONDS)


    with RESULTS_FILE.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


    RAW_FILE.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")


    statuses = Counter(item["http_status"] for item in raw)
    print(f"\nWrote {RESULTS_FILE.name} ({len(rows)} rows) and {RAW_FILE.name}.")
    print("HTTP statuses:", dict(statuses))
    print("Next: review outcome and notes by hand, then run: python -m eval.run_eval --summarize")



def summarize() -> None:
    if not RESULTS_FILE.exists():
        sys.exit("eval/results.csv not found. Run: python -m eval.run_eval")


    with RESULTS_FILE.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))


    outcomes = Counter(row["outcome"].strip() for row in rows)
    unreviewed = [row["id"] for row in rows if not row["outcome"].strip()]
    unknown = sorted({row["outcome"].strip() for row in rows
                      if row["outcome"].strip() and row["outcome"].strip() not in VALID_OUTCOMES})
    missing_notes = [row["id"] for row in rows
                     if row["outcome"].strip() in FAILURE_OUTCOMES and not row["notes"].strip()]


    failures = {outcome: outcomes.get(outcome, 0) for outcome in sorted(FAILURE_OUTCOMES)}


    print(f"Questions:             {len(rows)}")
    print(f"Not yet reviewed:      {len(unreviewed)}")
    print(f"Correct answers:       {outcomes.get('correct', 0)}")
    print(f"Correct refusals:      {outcomes.get('correct_refusal', 0)}")
    print(f"Failures:              {sum(failures.values())}")
    for outcome, count in failures.items():
        print(f"  {outcome:<20} {count}")


    if unreviewed:
        print(f"\nNot yet reviewed (ids): {', '.join(unreviewed)}")
    if unknown:
        print(f"\nUnknown outcome values, not counted: {', '.join(unknown)}")
    if missing_notes:
        print(f"\nFailures without notes (ids): {', '.join(missing_notes)}")



def main() -> None:
    parser = argparse.ArgumentParser(description="Run the 15 test questions and summarise the reviewed results.")
    parser.add_argument("--summarize", action="store_true", help="count outcomes in results.csv")
    parser.add_argument("--force", action="store_true", help="overwrite results.csv when collecting")
    parser.add_argument("--base-url", default=None, help="service address, default http://localhost:PORT")
    args = parser.parse_args()


    load_dotenv()


    if args.summarize:
        summarize()
        return


    base_url = args.base_url or f"http://localhost:{os.getenv('PORT', '8000')}"
    collect(base_url, args.force)



if __name__ == "__main__":
    main()