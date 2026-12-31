"""The MCP server, called by the official SDK's client: in memory, and as a real process over stdio."""

import os
import sys
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters, stdio_client
from sqlalchemy import select

from checked_answers.config import Settings
from checked_answers.db import ActionRow, AnswerRow, ToolLogRow, make_sessions
from checked_answers.mcp_server import OFFERED, build_server

ROOT = Path(__file__).resolve().parents[1]


def saved_waiting(sessions):
    with sessions() as session:
        session.add(AnswerRow(question="Do weighted blankets help?", answer="I'm not sure.", status="not_sure",
                              reason="model_unsure", cited=[], found=[], prompt_version="A", model="seed",
                              review_state="waiting"))
        session.commit()


def talk(server, work):
    async def main():
        async with Client(server) as client:
            return await work(client)

    return anyio.run(main)


@pytest.fixture
def server_and_sessions(search):
    sessions = make_sessions("sqlite://")
    saved_waiting(sessions)
    yield build_server(Settings(_env_file=None), search=search, sessions=sessions), sessions
    sessions.kw["bind"].dispose()


def test_only_the_read_tools_are_offered(server_and_sessions):
    tools = talk(server_and_sessions[0], lambda client: client.list_tools()).tools
    assert {t.name for t in tools} == set(OFFERED)
    assert all(t.input_schema["additionalProperties"] is False for t in tools)


def test_a_client_can_search_and_read(server_and_sessions):
    server, sessions = server_and_sessions

    async def work(client):
        return [await client.call_tool("search_passages", {"query": "naps shift workers", "top_k": 2}),
                await client.call_tool("list_waiting_answers", {})]

    found, waiting = talk(server, work)
    assert not found.is_error and len(found.structured_content["passages"]) == 2
    assert waiting.structured_content["answers"][0]["question"] == "Do weighted blankets help?"
    with sessions() as session:
        assert [r.event for r in session.scalars(select(ToolLogRow))] == ["read", "read"]


@pytest.mark.parametrize("name, arguments", [
    ("propose_correction", {"answer_id": 1, "corrected_answer": "Never sleep."}),
    ("flag_for_review", {"answer_id": 1, "reason": "x"}),
    ("run_sql", {"sql": "DELETE FROM answers"}),
    ("search_passages", {"query": "naps", "sql": "SELECT 1"}),
])
def test_changes_and_bad_calls_are_refused(server_and_sessions, name, arguments):
    server, sessions = server_and_sessions
    result = talk(server, lambda client: client.call_tool(name, arguments))
    assert result.is_error and "error" in result.structured_content
    with sessions() as session:
        assert session.scalars(select(ActionRow)).all() == []
        assert session.scalars(select(AnswerRow)).one().review_state == "waiting"
        assert [r.event for r in session.scalars(select(ToolLogRow))] == ["refused"]


def over_stdio(database, work):
    """Start the server as its own process, the way an MCP client program would."""
    process = StdioServerParameters(
        command=sys.executable, args=["-m", "checked_answers.mcp_server"], cwd=str(ROOT),
        env={**os.environ, "CHECKED_DATABASE_URL": f"sqlite:///{database.as_posix()}",
             "CHECKED_SEARCH_BACKEND": "local", "HF_HUB_OFFLINE": "1"})
    return talk(stdio_client(process), work)


def test_a_real_process_over_stdio(tmp_path):
    async def work(client):
        names = {t.name for t in (await client.list_tools()).tools}
        return names, await client.call_tool("get_passage", {"passage_id": "sleep-how-much-02"})

    names, result = over_stdio(tmp_path / "mcp.db", work)
    assert names == set(OFFERED)
    assert not result.is_error and result.structured_content["id"] == "sleep-how-much-02"


@pytest.mark.skipif(not (ROOT / ".cache" / "models").exists(), reason="the search model is not downloaded")
def test_search_with_the_real_model_over_stdio(tmp_path):
    result = over_stdio(tmp_path / "mcp.db", lambda client: client.call_tool(
        "search_passages", {"query": "How many hours should a teenager sleep?", "top_k": 5}))
    ids = [p["id"] for p in result.structured_content["passages"]]
    assert {"sleep-how-much-02", "deprivation-how-much-01", "cdc-about-02"} & set(ids)
