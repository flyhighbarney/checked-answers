# API contract

JSON in and out. The exact shapes are the Pydantic models in `checked_answers/schemas.py`. The web page is served from `/` and uses these same-origin addresses.

| Call | In | Out | Notes |
|---|---|---|---|
| `POST /search` | `SearchRequest` | `SearchResponse` | `method` is `meaning` or `keyword` |
| `POST /answer` | `AnswerRequest` | `AnswerResponse` | Saves the answer. `not_sure` answers start as `waiting` |
| `GET /answers?review_state=waiting&limit=50` | | `AnswerResponse[]` | Newest first. Without `review_state`: all |
| `GET /answers/{id}` | | `AnswerResponse` | 404 if missing |
| `POST /answers/{id}/review` | `ReviewRequest` | `AnswerResponse` | Adds a decision; 422 if `corrected` has no text |
| `GET /answers/{id}/decisions` | | `Decision[]` | Oldest first; decisions are never changed or deleted |
| `POST /assistant` | `AssistantRequest` | `AssistantResponse` | A helper for the reviewer. The model calls tools; its text is not checked against sources. 503 if the model cannot be reached |
| `GET /actions?status=proposed` | | `Action[]` | Changes the model asked for. Newest first |
| `POST /actions/{id}/approve` | `{}` | `Action` | Applies the change once. 409 if already decided, 404 if missing. A JSON body is required |
| `POST /actions/{id}/reject` | `{}` | `Action` | Nothing changes |
| `GET /tool-log` | | `ToolLogEntry[]` | Every tool call and decision, newest first |
| `GET /dashboard` | | `Dashboard` | Live counts plus saved evaluation results |
| `GET /health` | | `{status, search_backend, passages, model, model_ready}` | `model_ready` is false when Ollama cannot be reached |

Rules
- Errors have the usual FastAPI shape: `{"detail": ...}` (`detail` is text, or a list for 422).
- `not_sure` reasons: `weak_match`, `model_unsure`, `bad_citation`, `model_offline`.
- An answer cites passages as `[1]`, `[2]`. Number `n` is `found[n-1]`; `sources` holds only the cited ones.
- A person can also review an `answered` answer (`review_state` `none`).
- After a correction, `AnswerResponse.answer` stays what the model wrote. The corrected text is in the decisions.

Tools
| Tool | Arguments | Changes data |
|---|---|---|
| `search_passages` | `query`, `top_k` (1 to 5) | No |
| `get_passage` | `passage_id` | No |
| `list_waiting_answers` | `limit` (1 to 10) | No |
| `get_answer` | `answer_id` | No |
| `propose_correction` | `answer_id`, `corrected_answer`, `note` | After approval |
| `flag_for_review` | `answer_id`, `reason` | After approval |

Arguments are checked against Pydantic models that refuse unknown fields. No tool takes SQL, and there is no tool that approves. The web page has no screen for actions yet: use `/docs`.
