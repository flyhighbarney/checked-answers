"""Compare search by meaning with keyword search on the 40 test questions.

Run: python evaluation/run_search.py
"""

import json
import platform
import random
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from checked_answers.config import settings  # noqa: E402
from checked_answers.search import build_backend, load_passages  # noqa: E402
from checked_answers.search.keyword import KeywordSearch  # noqa: E402

OUT = ROOT / "evaluation" / "results" / "search.json"


def rank_of_first_right(hits, expected) -> int | None:
    return next((n for n, hit in enumerate(hits, 1) if hit.passage.id in expected), None)


def summary(name: str, ranks: list[int | None]) -> dict:
    total = len(ranks)
    return {
        "name": name,
        "hit_at_1": sum(r == 1 for r in ranks) / total,
        "hit_at_5": sum(r is not None for r in ranks) / total,
        "mrr": round(sum(1 / r for r in ranks if r) / total, 4),
    }


def paired_range(a: list, b: list, rounds: int = 10_000) -> list[float]:
    """95% bootstrap range for the difference in 'right passage in the top 5' (a minus b)."""
    rng = random.Random(7)
    diffs = [(x is not None) - (y is not None) for x, y in zip(a, b)]
    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(rounds))
    return [round(means[int(rounds * 0.025)], 3), round(means[int(rounds * 0.975)], 3)]


def main() -> None:
    questions = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8"))["test"]
    passages = load_passages(settings.passages_path)
    methods = {"meaning": build_backend(settings, passages), "keyword": KeywordSearch(passages)}
    ranks = {name: [rank_of_first_right(m.search(q["question"], 5), q["expected"]) for q in questions]
             for name, m in methods.items()}
    result = {
        "date": date.today().isoformat(), "questions": len(questions), "passages": len(passages), "top_k": 5,
        "embedding_model": settings.embedding_model, "backend": methods["meaning"].name,
        "python": platform.python_version(),
        "methods": [summary(name, r) for name, r in ranks.items()],
        "hit_at_5_difference_95_range": paired_range(ranks["meaning"], ranks["keyword"]),
        "by_style": {style: [summary(name, [r for r, q in zip(rs, questions) if q["style"] == style])
                             for name, rs in ranks.items()] for style in ("plain", "different_words")},
        "details": [{"id": q["id"], "question": q["question"], "style": q["style"],
                     "meaning_rank": ranks["meaning"][i], "keyword_rank": ranks["keyword"][i]}
                    for i, q in enumerate(questions)],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in result.items() if k != "details"}, indent=2))


if __name__ == "__main__":
    main()
