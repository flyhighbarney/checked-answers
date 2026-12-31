"""Ask the local model every test question with prompt A and prompt B, and save the answers.

Uses the 40 answerable and 12 unanswerable test questions. Needs Ollama.
Run: python evaluation/run_prompts.py            (continues where it stopped)
     python evaluation/run_prompts.py --score    (after the judgements are written)

"Right" is decided in two ways:
- a question the text cannot answer: right only if the app said "not sure" (checked by code);
- an answerable question: judged by reading the answer against the written answer points.
  Judgements go in results/judgements.json as {"key": true/false}. The reading list
  hides which prompt wrote each answer.
"""

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checked_answers.answering import draft_answer  # noqa: E402
from checked_answers.api import build_model  # noqa: E402
from checked_answers.config import settings  # noqa: E402
from checked_answers.search import build_backend, load_passages  # noqa: E402

RESULTS = ROOT / "evaluation" / "results"
ANSWERS = RESULTS / "prompt_answers.jsonl"
TO_JUDGE = RESULTS / "to_judge.json"
JUDGED = RESULTS / "judgements.json"


def questions() -> list[dict]:
    data = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8"))
    return [{**q, "answerable": part == "test"} for part in ("test", "test_no_answer") for q in data[part]]


def key(row: dict) -> str:
    return hashlib.sha256(f"{row['id']}|{row['answer']}".encode()).hexdigest()[:12]


def read_answers() -> list[dict]:
    return [json.loads(line) for line in ANSWERS.open(encoding="utf-8")] if ANSWERS.exists() else []


def ask_all() -> None:
    model = build_model(settings)
    if not model.ready():
        sys.exit(f"Ollama is not reachable at {settings.ollama_url}, or {model.name} is not installed.")
    search = build_backend(settings, load_passages(settings.passages_path))
    done = {(r["id"], r["prompt"]) for r in read_answers()}
    RESULTS.mkdir(parents=True, exist_ok=True)
    with ANSWERS.open("a", encoding="utf-8", newline="\n") as fh:
        for q in questions():
            found = search.search(q["question"], settings.top_k)
            for prompt in "AB":
                if (q["id"], prompt) in done:
                    continue
                draft = draft_answer(q["question"], found, model, prompt, settings.min_score)
                if draft.reason == "model_offline":
                    sys.exit("The model stopped answering. Run this again to continue.")
                row = {"id": q["id"], "prompt": prompt, "answerable": q["answerable"], "status": draft.status,
                       "reason": draft.reason, "answer": draft.answer, "model": model.name,
                       "cited": [found[n - 1].passage.id for n in draft.cited]}
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                fh.flush()
    by_id = {q["id"]: q for q in questions()}
    items = {key(r): {"question": by_id[r["id"]]["question"], "answer_points": by_id[r["id"]]["answer_points"],
                      "answer": r["answer"]}
             for r in read_answers() if r["answerable"] and r["status"] == "answered"}
    TO_JUDGE.write_text(json.dumps(dict(sorted(items.items())), indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(f"{len(read_answers())} answers saved, {len(items)} different ones to judge in {TO_JUDGE.name}")


def score() -> None:
    judged = json.loads(JUDGED.read_text(encoding="utf-8"))
    rows, out = read_answers(), []
    expected = len(questions())
    for prompt in "AB":
        mine = [r for r in rows if r["prompt"] == prompt]
        if len(mine) != expected:
            sys.exit(f"Prompt {prompt} has {len(mine)} of {expected} answers. Run without --score first.")
        good = [r for r in mine if r["answerable"]]
        none = [r for r in mine if not r["answerable"]]
        right_answers = sum(r["status"] == "answered" and judged[key(r)] for r in good)
        right_not_sure = sum(r["status"] == "not_sure" for r in none)
        out.append({"prompt_version": prompt, "questions": len(mine),
                    "answered": sum(r["status"] == "answered" for r in mine),
                    "right": right_answers + right_not_sure,
                    "right_rate": round((right_answers + right_not_sure) / len(mine), 4),
                    "answerable": len(good), "answerable_right": right_answers,
                    "answerable_not_sure": sum(r["status"] == "not_sure" for r in good),
                    "unanswerable": len(none), "unanswerable_not_sure": right_not_sure,
                    "not_sure_reasons": {x: sum(r["reason"] == x for r in mine)
                                         for x in ("weak_match", "model_unsure", "bad_citation")}})
    result = {"date": date.today().isoformat(), "model": rows[0]["model"], "min_score": settings.min_score,
              "judged_by": judged.get("_judged_by", ""), "prompts": out}
    (RESULTS / "prompts.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", action="store_true")
    score() if parser.parse_args().score else ask_all()
