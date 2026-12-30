"""Download the public pages in data/sources.json and cut them into passages.

Only text is kept. Pictures, videos, captions and reference lists are dropped,
because some of those are licensed from other companies.

Run: python scripts/build_corpus.py            (uses saved pages in data/raw)
     python scripts/build_corpus.py --refresh  (downloads the pages again)
"""

import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data" / "sources.json"
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "passages.jsonl"

MAX_WORDS = 130
MIN_WORDS = 7
DROP = (
    "script, style, noscript, nav, figure, figcaption, form, button, svg, video, iframe, footer, "
    "[role=navigation], .breadcrumbs, .usa-modal, .visually-hidden, .node--type-callout, .dfe-section__nav, .on-this-page"
)
STOP = re.compile(
    r"^(for more information|key references|references|acknowledg|sources?$|content source|"
    r"on this page|related|resources|more resources|nccih clearinghouse|other references)", re.I
)


HEADINGS = ["h2", "h3", "h4", "h5"]


def is_only_a_link(tag) -> bool:
    links = tag.find_all("a")
    return len(links) == 1 and clean(links[0].get_text(" ")) == clean(tag.get_text(" "))


def clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("\u200b", "").replace("\ufeff", "")).strip()
    return re.sub(r"\s+([.,;:!?)])", r"\1", text)


def blocks(html: str):
    """Return (page title, [(heading, paragraph text), ...]) in page order."""
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    kicker = h1.find(class_="ht-kicker")
    topic = clean(kicker.extract().get_text(" ")) if kicker else ""
    title = clean(h1.get_text(" "))
    if topic and topic.lower() not in title.lower():
        title = f"{topic}: {title}"
    main = soup.find("main") or soup.body
    for tag in main.select(DROP):
        tag.decompose()
    found, heading, skipping = [], title, False
    for tag in main.find_all([*HEADINGS, "p", "li", "tr"]):
        if tag.name in ("li", "tr") and tag.find(HEADINGS):
            continue  # its parts are read one by one
        if tag.name in ("p", "li") and any(not li.find(HEADINGS) for li in tag.find_parents(["li", "tr"])):
            continue  # already read as part of the outer item
        if tag.name == "li" and is_only_a_link(tag):
            continue  # a menu entry
        text = clean(tag.get_text(" "))
        if not text or text.lower() == "more information" and tag.name not in HEADINGS:
            continue
        if tag.name in HEADINGS:
            if tag.name == "h2" or not skipping:
                skipping = bool(STOP.match(text))
            if text.lower() != "more information":
                heading = text
        elif not skipping:
            found.append((heading, text))
    return title, found


def passages(page_id: str, found) -> list[tuple[str, str]]:
    """Join neighbouring paragraphs under one heading, up to MAX_WORDS."""
    out: list[tuple[str, str]] = []
    heading, buf = None, []

    def flush():
        if buf and len(" ".join(buf).split()) >= MIN_WORDS:
            out.append((heading, "\n".join(buf)))
        buf.clear()

    for head, text in found:
        for part in split_long(text):
            size = len(" ".join(buf + [part]).split())
            if head != heading or size > MAX_WORDS:
                flush()
                heading = head
            buf.append(part)
    flush()
    return out


def split_long(text: str) -> list[str]:
    if len(text.split()) <= MAX_WORDS:
        return [text]
    parts, cur = [], []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if cur and len(" ".join(cur + [sentence]).split()) > MAX_WORDS:
            parts.append(" ".join(cur))
            cur = []
        cur.append(sentence)
    return parts + [" ".join(cur)]


def download(page: dict, refresh: bool) -> str:
    path = RAW / f"{page['id']}.html"
    if refresh or not path.exists():
        response = httpx.get(page["url"], follow_redirects=True, timeout=40)
        response.raise_for_status()
        path.write_text(response.text, encoding="utf-8")
    return path.read_text(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    pages = json.loads(SOURCES.read_text(encoding="utf-8"))["pages"]
    with ThreadPoolExecutor(6) as pool:
        htmls = list(pool.map(lambda p: download(p, args.refresh), pages))
    seen, rows = set(), []
    for page, html in zip(pages, htmls):
        title, found = blocks(html)
        kept = 0
        for heading, text in passages(page["id"], found):
            if text in seen:  # the same paragraph is reused on several pages
                continue
            seen.add(text)
            kept += 1
            rows.append({"id": f"{page['id']}-{kept:02d}", "page_id": page["id"], "title": title,
                         "heading": heading, "text": text, "url": page["url"], "publisher": page["publisher"]})
        print(f"{page['id']:22} {kept:3} passages  {title}")
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(rows)} passages from {len(pages)} pages -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
