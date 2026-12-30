"""Choose the "I'm not sure" cut-off on the 20 development questions, then report it once on the test set.

Run: python evaluation/choose_threshold.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checked_answers.config import settings  # noqa: E402
from checked_answers.search import build_backend, load_passages  # noqa: E402

OUT = ROOT / "evaluation" / "results" / "threshold.json"


def counts(cut: float, answerable: list[float], unanswerable: list[float]) -> dict:
    return {"answerable_kept": sum(s >= cut for s in answerable), "answerable": len(answerable),
            "unanswerable_stopped": sum(s < cut for s in unanswerable), "unanswerable": len(unanswerable)}


def main() -> None:
    questions = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8"))
    search = build_backend(settings, load_passages(settings.passages_path))
    top = {part: [round(search.search(q["question"], 1)[0].score, 4) for q in questions[part]]
           for part in ("dev", "dev_no_answer", "test", "test_no_answer")}

    def balanced(cut: float) -> float:
        c = counts(cut, top["dev"], top["dev_no_answer"])
        return c["answerable_kept"] / c["answerable"] + c["unanswerable_stopped"] / c["unanswerable"]

    # On a tie take the lowest cut-off: the language model can still say "not sure" later.
    cuts = [n / 100 for n in range(0, 100)]
    best = max(cuts, key=lambda c: (round(balanced(c), 6), -c))
    result = {"rule": "highest balanced accuracy on dev; lowest cut-off on a tie", "chosen": best,
              "dev": counts(best, top["dev"], top["dev_no_answer"]),
              "test": counts(best, top["test"], top["test_no_answer"]), "top_scores": top}
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
