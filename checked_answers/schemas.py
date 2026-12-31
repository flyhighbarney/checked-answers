"""The API contract. The web page and the evaluation both rely on these shapes."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

NOTICE = "General information, not medical advice. Do not enter personal health details."


class Passage(BaseModel):
    id: str
    page_id: str
    title: str
    heading: str
    text: str
    url: str
    publisher: str


class Hit(BaseModel):
    passage: Passage
    score: float


class SearchRequest(BaseModel):
    question: str = Field(min_length=3, max_length=300)
    top_k: int = Field(default=5, ge=1, le=20)
    method: Literal["meaning", "keyword"] = "meaning"


class SearchResponse(BaseModel):
    hits: list[Hit]
    method: str
    notice: str = NOTICE


class AnswerRequest(BaseModel):
    question: str = Field(min_length=3, max_length=300)
    prompt_version: Literal["A", "B"] = "A"


Status = Literal["answered", "not_sure"]
ReviewState = Literal["none", "waiting", "approved", "corrected"]


class AnswerResponse(BaseModel):
    id: int
    question: str
    status: Status
    answer: str
    # Why the app was not sure: weak_match, model_unsure, bad_citation, model_offline
    reason: str | None = None
    sources: list[Hit]  # only the passages the answer cites
    found: list[Hit]  # everything the search returned
    prompt_version: str
    model: str
    review_state: ReviewState
    created_at: datetime
    notice: str = NOTICE


class ReviewRequest(BaseModel):
    decision: Literal["approved", "corrected"]
    corrected_answer: str | None = Field(default=None, max_length=4000)
    note: str | None = Field(default=None, max_length=500)


class Decision(BaseModel):
    id: int
    answer_id: int
    decision: str
    corrected_answer: str | None
    note: str | None
    created_at: datetime


class SearchMethodResult(BaseModel):
    name: str
    hit_at_1: float
    hit_at_5: float
    mrr: float


class PromptResult(BaseModel):
    prompt_version: str
    questions: int
    answered: int
    right: int  # judged right by the check described in evaluation/README.md
    right_rate: float


class Dashboard(BaseModel):
    answers_total: int
    answered: int
    not_sure: int
    waiting_review: int
    approved: int
    corrected: int
    approved_rate: float | None  # approved / (approved + corrected); None before any review
    search_results: list[SearchMethodResult]  # saved evaluation run, empty if not run
    prompt_results: list[PromptResult]  # saved evaluation run, empty if not run
    notice: str = NOTICE


class AssistantRequest(BaseModel):
    request: str = Field(min_length=3, max_length=500)


class ToolCallReport(BaseModel):
    tool: str
    arguments: object
    ok: bool
    result: dict
    action_id: int | None = None


class AssistantResponse(BaseModel):
    text: str  # written by the model and NOT checked against sources
    calls: list[ToolCallReport]
    stopped: bool
    notice: str = NOTICE


class Action(BaseModel):
    id: int
    tool: str
    arguments: dict
    request: str
    status: Literal["proposed", "approved", "rejected"]
    created_at: datetime
    decided_at: datetime | None


class ToolLogEntry(BaseModel):
    id: int
    event: str
    tool: str
    arguments: str
    detail: str
    action_id: int | None
    created_at: datetime
