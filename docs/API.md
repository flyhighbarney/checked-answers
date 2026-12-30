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
| `GET /dashboard` | | `Dashboard` | Live counts plus saved evaluation results |
| `GET /health` | | `{status, search_backend, passages, model, model_ready}` | `model_ready` is false when Ollama cannot be reached |

Rules
- Errors have the usual FastAPI shape: `{"detail": ...}` (`detail` is text, or a list for 422).
- `not_sure` reasons: `weak_match`, `model_unsure`, `bad_citation`, `model_offline`.
- An answer cites passages as `[1]`, `[2]`. Number `n` is `found[n-1]`; `sources` holds only the cited ones.
- A person can also review an `answered` answer (`review_state` `none`).
- After a correction, `AnswerResponse.answer` stays what the model wrote. The corrected text is in the decisions.
