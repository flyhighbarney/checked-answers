import json

import pytest

from checked_answers.config import ROOT
from checked_answers.search.keyword import KeywordSearch
from checked_answers.search.pinecone_backend import PineconeSearch
from conftest import WordEncoder


def test_every_passage_has_a_listed_source(passages):
    sources = json.loads((ROOT / "data" / "sources.json").read_text(encoding="utf-8"))
    urls = {page["url"]: page["publisher"] for page in sources["pages"]}
    assert len({p.id for p in passages}) == len(passages)
    assert all(urls[p.url] == p.publisher and p.publisher in sources["publishers"] for p in passages)


@pytest.mark.parametrize("method", ["meaning", "keyword"])
def test_search_returns_ranked_passages(make_client, method):
    body = {"question": "How does caffeine affect sleep?", "top_k": 4, "method": method}
    data = make_client().post("/search", json=body).json()
    scores = [hit["score"] for hit in data["hits"]]
    assert len(scores) == 4 and scores == sorted(scores, reverse=True)
    assert "not medical advice" in data["notice"]
    if method == "keyword":  # the stand-in encoder is too simple to judge by meaning
        assert "caffeine" in data["hits"][0]["passage"]["text"].lower()


@pytest.mark.parametrize("body", [{}, {"question": "hi"}, {"question": "x" * 301}, {"question": "sleep?", "top_k": 0}])
def test_search_refuses_bad_input(make_client, body):
    assert make_client().post("/search", json=body).status_code == 422


def test_keyword_search_has_no_result_for_unknown_words(passages):
    assert KeywordSearch(passages).search("zzzz qqqq", 5) == []


class FakePineconeIndex:
    def __init__(self):
        self.rows = {}

    def upsert(self, vectors):
        self.rows.update({row["id"]: row["values"] for row in vectors})

    def query(self, vector, top_k):
        scored = [{"id": i, "score": sum(a * b for a, b in zip(v, vector))} for i, v in self.rows.items()]
        return {"matches": sorted(scored, key=lambda m: -m["score"])[:top_k]}


class FakePinecone:
    def __init__(self):
        self.index = FakePineconeIndex()

    def has_index(self, name):
        return True

    def Index(self, name):
        return self.index


def test_pinecone_backend_gives_the_same_order_as_local(passages, search):
    """Checks our code against a stand-in. It does not prove the real service works."""
    backend = PineconeSearch(passages, WordEncoder(), "", "test", client=FakePinecone())
    assert backend.upload() == len(passages)
    question = "treatment for restless sleep and snoring"
    assert [h.passage.id for h in backend.search(question, 5)] == [h.passage.id for h in search.search(question, 5)]
