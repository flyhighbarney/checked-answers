"""The web API. See docs/API.md."""

import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .answering import ChatModel, ModelOffline, OllamaModel, draft_answer
from .assistant import run_assistant
from .config import ROOT, Settings, settings as default_settings
from .db import ActionRow, AnswerRow, DecisionRow, ToolLogRow, make_sessions
from .local_model import TransformersModel
from .privacy import has_contact_details
from .schemas import (Action, AnswerRequest, AnswerResponse, AssistantRequest, AssistantResponse, Dashboard,
                      Decision, Hit, ReviewRequest, ReviewState, SearchRequest, SearchResponse, ToolLogEntry)
from .search import SearchBackend, build_backend, load_passages
from .search.keyword import KeywordSearch
from .tools import Context, ToolError, decide

RESULTS = ROOT / "evaluation" / "results"
WEB = ROOT / "web" / "dist"


def to_response(row: AnswerRow) -> AnswerResponse:
    found = [Hit(**hit) for hit in row.found]
    return AnswerResponse(
        id=row.id, question=row.question, status=row.status, answer=row.answer, reason=row.reason,
        sources=[found[n - 1] for n in row.cited], found=found, prompt_version=row.prompt_version,
        model=row.model, review_state=row.review_state, created_at=row.created_at,
    )


def read_results(name: str, key: str) -> list:
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8"))[key] if path.exists() else []


def build_model(config: Settings):
    if config.model_backend == "transformers":
        return TransformersModel(config.hf_model, str(config.model_cache / "hf" / "hub"))
    return OllamaModel(config.ollama_url, config.ollama_model)


def create_app(config: Settings = default_settings, search: SearchBackend | None = None,
               model: ChatModel | None = None, web_dir: Path = WEB) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        passages = load_passages(config.passages_path)
        app.state.passages = passages
        app.state.search = search or build_backend(config, passages)
        app.state.keyword = KeywordSearch(passages)
        app.state.model = model or build_model(config)
        app.state.sessions = make_sessions(config.database_url)
        yield
        app.state.sessions.kw["bind"].dispose()

    app = FastAPI(title="Checked Answers", lifespan=lifespan,
                  description="General information about sleep, not medical advice.")

    def db(request: Request):
        with request.app.state.sessions() as session:
            yield session

    def refuse_contact_details(*texts: str | None) -> None:
        if any(t and has_contact_details(t) for t in texts):
            raise HTTPException(422, "Please remove email addresses, phone numbers and other long numbers. "
                                     "Nothing was saved.")

    def get_row(session: Session, answer_id: int) -> AnswerRow:
        row = session.get(AnswerRow, answer_id)
        if row is None:
            raise HTTPException(404, "There is no answer with that number.")
        return row

    @app.post("/search")
    def search_passages(body: SearchRequest, request: Request) -> SearchResponse:
        backend = request.app.state.keyword if body.method == "keyword" else request.app.state.search
        return SearchResponse(hits=backend.search(body.question, body.top_k), method=body.method)

    @app.post("/answer")
    def answer(body: AnswerRequest, request: Request, session: Session = Depends(db)) -> AnswerResponse:
        refuse_contact_details(body.question)
        state = request.app.state
        found = state.search.search(body.question, config.top_k)
        draft = draft_answer(body.question, found, state.model, body.prompt_version, config.min_score)
        row = AnswerRow(
            question=body.question, status=draft.status, answer=draft.answer, reason=draft.reason,
            cited=draft.cited, found=[hit.model_dump() for hit in found], prompt_version=body.prompt_version,
            model=state.model.name, review_state="waiting" if draft.status == "not_sure" else "none",
        )
        session.add(row)
        session.commit()
        return to_response(row)

    @app.get("/answers")
    def list_answers(review_state: ReviewState | None = None, limit: int = Query(50, ge=1, le=200),
                     session: Session = Depends(db)) -> list[AnswerResponse]:
        query = select(AnswerRow).order_by(AnswerRow.id.desc()).limit(limit)
        if review_state:
            query = query.where(AnswerRow.review_state == review_state)
        return [to_response(row) for row in session.scalars(query)]

    @app.get("/answers/{answer_id}")
    def one_answer(answer_id: int, session: Session = Depends(db)) -> AnswerResponse:
        return to_response(get_row(session, answer_id))

    @app.post("/answers/{answer_id}/review")
    def review(answer_id: int, body: ReviewRequest, session: Session = Depends(db)) -> AnswerResponse:
        row = get_row(session, answer_id)
        corrected = (body.corrected_answer or "").strip() or None
        if body.decision == "corrected" and corrected is None:
            raise HTTPException(422, "Write the corrected answer first.")
        refuse_contact_details(corrected, body.note)
        session.add(DecisionRow(answer_id=row.id, decision=body.decision, note=body.note,
                                corrected_answer=corrected if body.decision == "corrected" else None))
        row.review_state = body.decision
        session.commit()
        return to_response(row)

    @app.get("/answers/{answer_id}/decisions")
    def decisions(answer_id: int, session: Session = Depends(db)) -> list[Decision]:
        get_row(session, answer_id)
        rows = session.scalars(select(DecisionRow).where(DecisionRow.answer_id == answer_id).order_by(DecisionRow.id))
        return [Decision.model_validate(row, from_attributes=True) for row in rows]

    @app.post("/assistant")
    def assistant(body: AssistantRequest, request: Request, session: Session = Depends(db)) -> AssistantResponse:
        refuse_contact_details(body.request)
        state = request.app.state
        context = Context(session, state.search, {p.id: p for p in state.passages})
        try:
            run = run_assistant(body.request, state.model, context)
        except ModelOffline:
            raise HTTPException(503, "The model cannot be reached. Proposals already saved are still waiting.")
        return AssistantResponse.model_validate(run, from_attributes=True)

    @app.get("/actions")
    def actions(status: str | None = None, session: Session = Depends(db)) -> list[Action]:
        query = select(ActionRow).order_by(ActionRow.id.desc()).limit(200)
        if status:
            query = query.where(ActionRow.status == status)
        return [Action.model_validate(row, from_attributes=True) for row in session.scalars(query)]

    def decision(session: Session, action_id: int, approve: bool) -> Action:
        try:
            row = decide(session, action_id, approve)
        except LookupError as error:
            raise HTTPException(404, str(error))
        except ToolError as error:
            session.rollback()
            raise HTTPException(409, str(error))
        return Action.model_validate(row, from_attributes=True)

    # A JSON body is required so that a form on another web site cannot approve anything.
    @app.post("/actions/{action_id}/approve")
    def approve(action_id: int, body: dict, session: Session = Depends(db)) -> Action:
        return decision(session, action_id, True)

    @app.post("/actions/{action_id}/reject")
    def reject(action_id: int, body: dict, session: Session = Depends(db)) -> Action:
        return decision(session, action_id, False)

    @app.get("/tool-log")
    def tool_log(session: Session = Depends(db)) -> list[ToolLogEntry]:
        rows = session.scalars(select(ToolLogRow).order_by(ToolLogRow.id.desc()).limit(200))
        return [ToolLogEntry.model_validate(row, from_attributes=True) for row in rows]

    @app.get("/dashboard")
    def dashboard(session: Session = Depends(db)) -> Dashboard:
        by_status = dict(session.execute(select(AnswerRow.status, func.count()).group_by(AnswerRow.status)).all())
        by_review = dict(session.execute(
            select(AnswerRow.review_state, func.count()).group_by(AnswerRow.review_state)).all())
        approved, corrected = by_review.get("approved", 0), by_review.get("corrected", 0)
        return Dashboard(
            answers_total=sum(by_status.values()), answered=by_status.get("answered", 0),
            not_sure=by_status.get("not_sure", 0), waiting_review=by_review.get("waiting", 0),
            approved=approved, corrected=corrected,
            approved_rate=approved / (approved + corrected) if approved + corrected else None,
            search_results=read_results("search.json", "methods"),
            prompt_results=read_results("prompts.json", "prompts"),
        )

    @app.get("/health")
    def health(request: Request) -> dict:
        state = request.app.state
        return {"status": "ok", "search_backend": state.search.name, "passages": len(state.passages),
                "model": state.model.name, "model_ready": state.model.ready()}

    if web_dir.exists():
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
    return app
