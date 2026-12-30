from conftest import FakeModel

QUESTION = {"question": "Can naps help shift workers?"}


def test_review_records_every_decision(make_client):
    client = make_client(FakeModel("NOT SURE"))
    answer_id = client.post("/answer", json=QUESTION).json()["id"]
    assert [a["id"] for a in client.get("/answers?review_state=waiting").json()] == [answer_id]
    url = f"/answers/{answer_id}/review"
    assert client.post(url, json={"decision": "approved", "note": "Right to say so"}).json()["review_state"] == "approved"
    after = client.post(url, json={"decision": "corrected", "corrected_answer": " Short naps can help. "}).json()
    assert after["review_state"] == "corrected" and after["answer"] == "I'm not sure."
    log = client.get(f"/answers/{answer_id}/decisions").json()
    assert [(d["decision"], d["corrected_answer"]) for d in log] == [
        ("approved", None), ("corrected", "Short naps can help.")]
    assert client.get("/answers?review_state=waiting").json() == []


def test_correction_needs_text_and_a_real_answer(make_client):
    client = make_client()
    answer_id = client.post("/answer", json=QUESTION).json()["id"]
    assert client.post(f"/answers/{answer_id}/review",
                       json={"decision": "corrected", "corrected_answer": "  "}).status_code == 422
    assert client.get(f"/answers/{answer_id}/decisions").json() == []
    assert client.post("/answers/999/review", json={"decision": "approved"}).status_code == 404
    assert client.get("/answers/999").status_code == 404


def test_dashboard_counts(make_client):
    model = FakeModel()
    client = make_client(model)
    assert client.get("/dashboard").json()["approved_rate"] is None
    for text in ("Yes. [1]", "Yes. [2]", "NOT SURE"):
        model.text = text
        client.post("/answer", json=QUESTION)
    client.post("/answers/1/review", json={"decision": "approved"})
    client.post("/answers/2/review", json={"decision": "corrected", "corrected_answer": "No."})
    data = client.get("/dashboard").json()
    counts = [data[k] for k in ("answers_total", "answered", "not_sure", "waiting_review", "approved", "corrected")]
    assert counts == [3, 2, 1, 1, 1, 1] and data["approved_rate"] == 0.5


def test_answers_survive_a_restart(make_client, tmp_path):
    url = f"sqlite:///{(tmp_path / 'a.db').as_posix()}"
    saved = make_client(database_url=url).post("/answer", json=QUESTION).json()
    assert make_client(database_url=url).get(f"/answers/{saved['id']}").json()["answer"] == saved["answer"]
