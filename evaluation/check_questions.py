"""Check evaluation/questions.json against data/passages.jsonl. Standard library only."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = HERE / "questions.json"
PASSAGES = HERE.parent / "data" / "passages.jsonl"

# section name: (id prefix, required count, required fields)
ANSWERED = {"id", "question", "expected", "answer_points", "style"}
UNANSWERED = {"id", "question", "why"}
SECTIONS = {
    "test": ("q", 40, ANSWERED),
    "test_no_answer": ("n", 12, UNANSWERED),
    "dev": ("d", 10, ANSWERED),
    "dev_no_answer": ("e", 10, UNANSWERED),
}
STYLES = ("plain", "different_words")


def fail(message):
    sys.exit(f"FAIL: {message}")


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def main():
    try:
        data = json.loads(QUESTIONS.read_text(encoding="utf-8"))
        with PASSAGES.open(encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        pages = {row["id"]: row["page_id"] for row in rows}
    except (OSError, ValueError, KeyError) as error:
        fail(f"cannot read input: {error!r}")

    if not isinstance(data, dict) or set(data) != {"about", *SECTIONS}:
        fail(f"top level must have exactly: about, {', '.join(SECTIONS)}")
    if not is_text(data["about"]):
        fail("'about' must be non-empty text")

    seen_questions = set()
    for name, (prefix, count, fields) in SECTIONS.items():
        items = data[name]
        if not isinstance(items, list) or len(items) != count:
            fail(f"{name} must be a list of exactly {count} items")
        for number, item in enumerate(items, 1):
            wanted_id = f"{prefix}{number:02d}"
            if not isinstance(item, dict) or set(item) != fields:
                fail(f"{name} item {number} must have exactly the fields {sorted(fields)}")
            if item["id"] != wanted_id:
                fail(f"{name} item {number} must have id {wanted_id}, got {item['id']!r}")
            if not is_text(item["question"]):
                fail(f"{wanted_id}: empty question")
            key = " ".join(item["question"].lower().split()).rstrip("?.! ")
            if key in seen_questions:
                fail(f"{wanted_id}: duplicate question")
            seen_questions.add(key)
            words = len(item["question"].split())
            if not 5 <= words <= 20:
                fail(f"{wanted_id}: question has {words} words, needs 5 to 20")

            if fields is UNANSWERED:
                if not is_text(item["why"]):
                    fail(f"{wanted_id}: empty 'why'")
                continue
            if item["style"] not in STYLES:
                fail(f"{wanted_id}: style must be one of {STYLES}")
            expected = item["expected"]
            if not isinstance(expected, list) or not expected:
                fail(f"{wanted_id}: 'expected' must be a non-empty list")
            if len(set(expected)) != len(expected):
                fail(f"{wanted_id}: repeated expected id")
            unknown = [p for p in expected if p not in pages]
            if unknown:
                fail(f"{wanted_id}: unknown passage ids {unknown}")
            points = item["answer_points"]
            if not isinstance(points, list) or not 1 <= len(points) <= 3 or not all(map(is_text, points)):
                fail(f"{wanted_id}: 'answer_points' must be 1 to 3 non-empty strings")

    for name in ("test", "dev"):
        covered = {pages[p] for item in data[name] for p in item["expected"]}
        styles = {s: sum(item["style"] == s for item in data[name]) for s in STYLES}
        if name == "test" and len(covered) < 20:
            fail(f"test covers only {len(covered)} pages, needs 20")
        print(f"{name}: {len(data[name])} questions, {len(covered)} pages covered, style {styles}")
    print(f"no-answer: test {len(data['test_no_answer'])}, dev {len(data['dev_no_answer'])}")
    print("OK")


if __name__ == "__main__":
    main()
