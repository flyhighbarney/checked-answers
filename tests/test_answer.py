import httpx
import pytest

from checked_answers.answering import ModelOffline, OllamaModel, check_reply, read_citations
from conftest import FakeModel

QUESTION = {"question": "Can naps help shift workers?"}


def test_every_cited_source_was_in_the_search_results(make_client):
    client = make_client(FakeModel("Naps can help. [2] Keep a schedule. [1, 3]"))
    data = client.post("/answer", json=QUESTION).json()
    found = client.post("/search", json=QUESTION).json()["hits"]
    assert data["status"] == "answered" and data["review_state"] == "none"
    assert data["answer"].endswith("[1][3]")  # one link per source on the page
    assert [s["passage"]["id"] for s in data["sources"]] == [found[i]["passage"]["id"] for i in (1, 0, 2)]
    assert {s["passage"]["id"] for s in data["sources"]} <= {h["passage"]["id"] for h in found}


@pytest.mark.parametrize("reply", ["Naps help. [6]", "Naps help. [1] And more. [99]", "Naps help. [0]", "Naps help."])
def test_an_answer_citing_something_not_found_is_rejected(make_client, reply):
    data = make_client(FakeModel(reply)).post("/answer", json=QUESTION).json()
    assert (data["status"], data["reason"], data["sources"]) == ("not_sure", "bad_citation", [])
    assert reply not in data["answer"] and data["review_state"] == "waiting"


def test_weak_match_never_reaches_the_model(make_client):
    model = FakeModel()
    data = make_client(model, min_score=0.99).post("/answer", json=QUESTION).json()
    assert (data["status"], data["reason"]) == ("not_sure", "weak_match")
    assert model.calls == [] and len(data["found"]) == 5


@pytest.mark.parametrize("reply", ["NOT SURE", "Not sure.", "**NOT SURE**", "", "<think>hmm [1]</think>NOT SURE",
                                   "The passages mention naps [1], but NOT SURE"])
def test_model_can_say_not_sure(make_client, reply):
    data = make_client(FakeModel(reply)).post("/answer", json=QUESTION).json()
    assert data["reason"] == "model_unsure"


def test_model_offline_is_not_an_error_page(make_client):
    client = make_client(FakeModel(error=ModelOffline("down")))
    response = client.post("/answer", json=QUESTION)
    assert response.status_code == 200 and response.json()["reason"] == "model_offline"
    assert client.get("/health").json()["model_ready"] is False


def test_prompts_differ_and_carry_the_passages(make_client):
    model = FakeModel()
    client = make_client(model)
    for version in "AB":
        client.post("/answer", json={**QUESTION, "prompt_version": version})
    (system_a, user_a), (system_b, user_b) = model.calls
    assert system_a != system_b and user_a == user_b
    assert "[5]" in user_a and QUESTION["question"] in user_a


@pytest.mark.parametrize("text", ["I am a@b.com, can I nap?", "Call me on 555-123-4567 about naps"])
def test_contact_details_are_refused_and_not_saved(make_client, text):
    client = make_client()
    assert client.post("/answer", json={"question": text}).status_code == 422
    assert client.get("/answers").json() == []


def test_read_citations():
    assert read_citations("a [2][1] b [1, 3] c [x] [4]") == [2, 1, 3, 4]
    assert check_reply("", []).reason == "model_unsure"


def test_ollama_request_and_failure():
    model = OllamaModel("http://model.test", "m:1")
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "m:1"}]})
        return httpx.Response(200 if len(seen) < 3 else 500, json={"message": {"content": "Yes. [1]"}})

    model.client = httpx.Client(base_url="http://model.test", transport=httpx.MockTransport(handler))
    assert model.ready() and model.reply("s", "u") == "Yes. [1]"
    with pytest.raises(ModelOffline):
        model.reply("s", "u")
