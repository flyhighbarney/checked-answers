"""Written answers from Claude instead of the app's local model, prompt A only.

This measures Claude on the app's prompts. It does not measure the Ollama model the app uses.
Writing and judging are done by separate Claude agents in a Claude Code session; this script
does everything around them, with the app's own search, weak-match rule, prompt and source check.

    prepare WORK    write one prompt file per question that reaches the model, under random codes
    collect WORK    read the replies, run the source check, write the judging files
    score WORK      read the judgements and save the results

WORK is a scratch folder. Judge verdicts are correct, partly or wrong.
"""

import json
import random
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evaluation"))

from checked_answers.answering import PROMPTS, check_reply, user_message  # noqa: E402
from checked_answers.config import settings  # noqa: E402
from checked_answers.schemas import AnswerRequest  # noqa: E402
from checked_answers.search import build_backend, load_passages  # noqa: E402
from run_prompts import questions  # noqa: E402

OUT = ROOT / "evaluation" / "results" / "claude"
PROMPT = AnswerRequest.model_fields["prompt_version"].default  # what the app uses by default
VERDICTS = ("correct", "partly", "wrong")


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def searched():
    search = build_backend(settings, load_passages(settings.passages_path))
    for q in questions():
        yield q, search.search(q["question"], settings.top_k)


def prepare(work: Path) -> None:
    rows = []
    for q, found in searched():
        weak = not found or found[0].score < settings.min_score
        rows.append({"id": q["id"], "question": q["question"], "answerable": q["answerable"], "weak": weak,
                     "top_score": round(found[0].score, 4), "found": [h.passage.id for h in found]})
    asked = [r for r in rows if not r["weak"]]
    codes = random.Random(11).sample(range(1000, 9999), len(asked))
    found_by_id = {q["id"]: found for q, found in searched()}
    (work / "prompts").mkdir(parents=True, exist_ok=True)
    (work / "replies").mkdir(exist_ok=True)
    for row, code in zip(asked, codes):
        row["code"] = str(code)
        text = f"{PROMPTS[PROMPT]}\n\n{user_message(row['question'], found_by_id[row['id']])}\n"
        (work / "prompts" / f"{code}.txt").write_text(text, encoding="utf-8", newline="\n")
    write(OUT / "asked.json", {"prompt_version": PROMPT, "min_score": settings.min_score,
                               "system_prompt": PROMPTS[PROMPT], "questions": rows})
    print(f"{len(rows)} questions, {len(rows) - len(asked)} weak matches, {len(asked)} prompts to answer")


def collect(work: Path) -> None:
    found_by_id = {q["id"]: found for q, found in searched()}
    asked = read(OUT / "asked.json")["questions"]
    answers = []
    for row in asked:
        found = found_by_id[row["id"]]
        assert [h.passage.id for h in found] == row["found"], "search results changed"
        if row["weak"]:
            answers.append({**row, "reply": None, "status": "not_sure", "reason": "weak_match",
                            "answer": "I'm not sure.", "cited": []})
            continue
        reply = (work / "replies" / f"{row['code']}.txt").read_text(encoding="utf-8").strip()
        draft = check_reply(reply, found)
        answers.append({**row, "reply": reply, "status": draft.status, "reason": draft.reason,
                        "answer": draft.answer, "cited": [found[n - 1].passage.id for n in draft.cited]})
    write(OUT / "answers.json", answers)
    (work / "judge").mkdir(exist_ok=True)
    for a in answers:
        if a["status"] == "answered":
            passages = user_message(a["question"], found_by_id[a["id"]])
            (work / "judge" / f"{a['code']}.txt").write_text(
                f"{passages}\n\nAnswer to judge:\n{a['answer']}\n", encoding="utf-8", newline="\n")
    print({s: sum(a["status"] == s for a in answers) for s in ("answered", "not_sure")})


def score(work: Path) -> None:
    answers = read(OUT / "answers.json")
    judged = read(OUT / "judgements.json")
    points = {q["id"]: set(q.get("expected", [])) for q in questions()}
    answered = [a for a in answers if a["status"] == "answered"]
    missing = [a["id"] for a in answered if judged["verdicts"].get(a["id"], {}).get("verdict") not in VERDICTS]
    if missing:
        sys.exit(f"No verdict for: {missing}")

    def group(answerable: bool) -> dict:
        rows = [a for a in answers if a["answerable"] is answerable]
        said = [a for a in rows if a["status"] == "answered"]
        out = {"questions": len(rows), "answered": len(said), "not_sure": len(rows) - len(said),
               "not_sure_reasons": {x: sum(a["reason"] == x for a in rows)
                                    for x in ("weak_match", "model_unsure", "bad_citation")},
               "judged": {v: sum(judged["verdicts"][a["id"]]["verdict"] == v for a in said) for v in VERDICTS}}
        if answerable:
            out["answered_citing_an_expected_passage"] = sum(bool(points[a["id"]] & set(a["cited"])) for a in said)
        return out

    result = {"date": date.today().isoformat(), "prompt_version": PROMPT, "questions": len(answers),
              "sent_to_model": sum(not a["weak"] for a in answers), "written_by": judged["written_by"],
              "judged_by": judged["judged_by"], "answerable": group(True), "unanswerable": group(False)}
    write(OUT / "summary.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    command, folder = sys.argv[1], Path(sys.argv[2])
    {"prepare": prepare, "collect": collect, "score": score}[command](folder)
