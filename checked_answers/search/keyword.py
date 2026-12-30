"""Ordinary keyword search (BM25). The thing search by meaning has to beat."""

import re

import numpy as np
from rank_bm25 import BM25Okapi

from ..schemas import Hit, Passage
from .base import passage_text

STOPWORDS = frozenset(
    "a an and are as at be by can do does for from have how i if in is it me my of on or should so "
    "that the to was what when where which who why will with you your".split()
)


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS]


class KeywordSearch:
    name = "keyword"

    def __init__(self, passages: list[Passage]):
        self.passages = passages
        self.index = BM25Okapi([words(passage_text(p)) for p in passages])

    def search(self, question: str, top_k: int) -> list[Hit]:
        scores = self.index.get_scores(words(question))
        best = np.argsort(-scores, kind="stable")[:top_k]
        return [Hit(passage=self.passages[i], score=float(scores[i])) for i in best if scores[i] > 0]
