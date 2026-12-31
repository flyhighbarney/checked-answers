"""The only things a model can do besides writing text.

Every tool takes typed arguments (unknown fields are refused) and does one fixed thing.
There is no tool that takes SQL. Tools that change data only save a proposal: nothing
changes until a person approves it. Every call, and every decision, is logged.
"""

import json
from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .db import ActionRow, AnswerRow, DecisionRow, ToolLogRow, now
from .privacy import has_contact_details
from .schemas import Passage
from .search import SearchBackend


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SearchArgs(Args):
    query: str = Field(min_length=3, max_length=300, description="What to look for")
    top_k: int = Field(default=3, ge=1, le=5, description="How many passages")


class PassageArgs(Args):
    passage_id: str = Field(min_length=1, max_length=80, description="For example sleep-how-much-02")


class WaitingArgs(Args):
    limit: int = Field(default=5, ge=1, le=10, description="How many answers")


class AnswerArgs(Args):
    answer_id: int = Field(ge=1, description="The number of a saved answer")


class CorrectionArgs(Args):
    answer_id: int = Field(ge=1, description="The number of a saved answer")
    corrected_answer: str = Field(min_length=1, max_length=4000, description="The new text")
    note: str = Field(default="", max_length=500, description="Why")


class FlagArgs(Args):
    answer_id: int = Field(ge=1, description="The number of a saved answer")
    reason: str = Field(min_length=1, max_length=500, description="Why a person should look")


class ToolError(Exception):
    """A call that is refused. The message is safe to show to the model and to the person."""


@dataclass
class Context:
    session: Session
    search: SearchBackend
    passages: dict[str, Passage]


def _answer(session: Session, answer_id: int) -> AnswerRow:
    row = session.get(AnswerRow, answer_id)
    if row is None:
        raise ToolError("There is no answer with that number.")
    return row


def _passage(p: Passage) -> dict:
    return {"id": p.id, "title": p.title, "heading": p.heading, "text": p.text}


def search_passages(args: SearchArgs, ctx: Context) -> dict:
    hits = ctx.search.search(args.query, args.top_k)
    return {"passages": [{**_passage(h.passage), "score": round(h.score, 3)} for h in hits]}


def get_passage(args: PassageArgs, ctx: Context) -> dict:
    if args.passage_id not in ctx.passages:
        raise ToolError("There is no passage with that id.")
    return _passage(ctx.passages[args.passage_id])


def list_waiting_answers(args: WaitingArgs, ctx: Context) -> dict:
    rows = ctx.session.scalars(
        select(AnswerRow).where(AnswerRow.review_state == "waiting").order_by(AnswerRow.id).limit(args.limit))
    return {"answers": [{"answer_id": r.id, "question": r.question, "reason": r.reason} for r in rows]}


def get_answer(args: AnswerArgs, ctx: Context) -> dict:
    r = _answer(ctx.session, args.answer_id)
    return {"answer_id": r.id, "question": r.question, "answer": r.answer, "status": r.status,
            "review_state": r.review_state, "found_passage_ids": [h["passage"]["id"] for h in r.found]}


def apply_correction(args: CorrectionArgs, session: Session) -> None:
    row = _answer(session, args.answer_id)
    session.add(DecisionRow(answer_id=row.id, decision="corrected", corrected_answer=args.corrected_answer.strip(),
                            note=args.note or "Proposed by the model, approved by a person."))
    row.review_state = "corrected"


def apply_flag(args: FlagArgs, session: Session) -> None:
    _answer(session, args.answer_id).review_state = "waiting"


@dataclass(frozen=True)
class Tool:
    args: type[Args]
    description: str
    read: Callable[[Args, Context], dict] | None = None
    change: Callable[[Args, Session], None] | None = None  # runs only after approval


TOOLS: dict[str, Tool] = {
    "search_passages": Tool(SearchArgs, "Search the public health pages by meaning.", read=search_passages),
    "get_passage": Tool(PassageArgs, "Read one passage by its id.", read=get_passage),
    "list_waiting_answers": Tool(WaitingArgs, "List saved answers that wait for a person's review.",
                                 read=list_waiting_answers),
    "get_answer": Tool(AnswerArgs, "Read one saved answer.", read=get_answer),
    "propose_correction": Tool(CorrectionArgs, "Propose new text for a saved answer. A person must approve it.",
                               change=apply_correction),
    "flag_for_review": Tool(FlagArgs, "Propose sending a saved answer back to review. A person must approve it.",
                            change=apply_flag),
}


def tool_specs() -> list[dict]:
    specs = []
    for name, tool in TOOLS.items():
        schema = tool.args.model_json_schema()
        schema.pop("title", None)
        for field in schema["properties"].values():
            field.pop("title", None)
        specs.append({"type": "function",
                      "function": {"name": name, "description": tool.description, "parameters": schema}})
    return specs


def log(session: Session, event: str, tool: str, arguments: object, detail: str = "",
        action_id: int | None = None) -> None:
    text = json.dumps(arguments, ensure_ascii=False, default=str)
    if has_contact_details(text):
        text = json.dumps("removed: looked like contact details")
    session.add(ToolLogRow(event=event, tool=tool[:60], arguments=text[:6000], detail=detail[:500],
                           action_id=action_id))


@dataclass
class Outcome:
    result: dict
    ok: bool = True
    action_id: int | None = None


def call_tool(name: str, arguments: object, ctx: Context, request: str) -> Outcome:
    """Run a read tool, or save a proposal for a tool that changes data. Never changes data."""
    try:
        tool = TOOLS.get(name)
        if tool is None:
            raise ToolError("There is no tool with that name.")
        try:
            args = tool.args.model_validate(arguments)
        except ValidationError as error:
            bad = "; ".join(f"{'.'.join(map(str, e['loc'])) or 'arguments'}: {e['msg']}" for e in error.errors())
            raise ToolError(f"Arguments refused. {bad}") from error
        if tool.read:
            outcome = Outcome(tool.read(args, ctx))
            log(ctx.session, "read", name, arguments)
        else:
            _answer(ctx.session, args.answer_id)
            values = args.model_dump()
            if any(isinstance(v, str) and has_contact_details(v) for v in values.values()):
                raise ToolError("Email addresses, phone numbers and other long numbers are refused.")
            action = ActionRow(tool=name, arguments=values, request=request, status="proposed")
            ctx.session.add(action)
            ctx.session.flush()
            log(ctx.session, "proposed", name, values, action_id=action.id)
            outcome = Outcome({"status": "waiting for a person's approval; nothing has changed",
                               "action_id": action.id}, action_id=action.id)
    except ToolError as error:
        log(ctx.session, "refused", name, arguments, str(error))
        outcome = Outcome({"error": str(error)}, ok=False)
    ctx.session.commit()
    return outcome


def decide(session: Session, action_id: int, approve: bool) -> ActionRow:
    """A person's decision. A proposal can be decided once."""
    action = session.get(ActionRow, action_id)
    if action is None:
        raise LookupError("There is no action with that number.")
    status = "approved" if approve else "rejected"
    # One conditional update, so two approvals at the same moment cannot both apply it.
    taken = session.execute(update(ActionRow).where(ActionRow.id == action_id, ActionRow.status == "proposed")
                            .values(status=status, decided_at=now()))
    if taken.rowcount != 1:
        raise ToolError("That action was already decided.")
    if approve:
        tool = TOOLS[action.tool]
        tool.change(tool.args.model_validate(action.arguments), session)
    log(session, status, action.tool, action.arguments, action_id=action_id)
    session.commit()
    session.refresh(action)
    return action
