# Checked Answers

A small demo of AI answers you can check. It covers sleep and health.

**Not finished:** the search half is measured. The answer-writing half has been tried with Claude standing in (see below), but **not with the local model the app actually uses**, so the app itself is not yet a measured retrieval-augmented answering system.

It finds passages by meaning in 29 public pages, answers only from those passages, and shows them. When it cannot, it says "I'm not sure" and saves the question for a person to review. A dashboard shows the measured quality.

**General information, not medical advice.** Do not enter personal health details.

## What works today

| Part | State |
|---|---|
| Search by meaning, keyword search | Works, measured below |
| Web page: ask, review, dashboard | Works, checked in a browser on desktop and phone sizes |
| Reviews saved in SQL (SQLite) | Works |
| Answers written by the local Qwen model | Code and tests are ready. **Not measured with a real model.** When Ollama cannot be reached, the app says "I'm not sure" and shows the passages |
| Answers written by Claude instead, on the app's prompts | Measured once, prompt A only, judged by other Claude agents. [Results](#written-answers-with-claude-standing-in) |
| Prompt A against prompt B | Script is ready, **not measured** |
| Tools for the reviewer's helper, with approval and log | Tested with a scripted stand-in model. **Whether a real model picks the right tool is not measured** |
| MCP server (read tools only, local stdio) | Works with the official SDK's client, including as a separate process. **Not tried with a desktop MCP app** |
| Pinecone | Code is ready and tested with a stand-in. **Never run against the real service** |
| PostgreSQL | Supported in the code, **not tested** |
| Dockerfile and GitHub Actions | On December 31, 2026, GitHub Actions passed the Python tests, the web tests and build, and `docker build`. The image has **not been run** |

## Measured search results

December 30, 2026. 40 questions, 221 passages. The questions and their expected passages were [committed](evaluation/questions.json) before the first search run, and nothing was tuned on them.

| | Right passage in the top 5 | Right passage first | MRR |
|---|---|---|---|
| **By meaning** (all-MiniLM-L6-v2) | **38 of 40 (95%)** | 28 of 40 (70%) | 0.80 |
| **Keyword** (BM25) | 25 of 40 (62.5%) | 15 of 40 (37.5%) | 0.48 |

The gap in the top 5 is 32.5 points (95% bootstrap range: 17.5 to 47.5).

- With different words from the page (19 questions): 95% by meaning, 32% by keyword.
- With words like the page (21 questions): 95% and 90%. Keyword search is almost as good here.
- The two misses by meaning: "Which doctor-ordered sleeping pills can get you hooked?" and "How long should an adult nap?"

**Saying "not sure" from the search score alone is weak.** The cut-off (0.34) was chosen on 20 separate questions. On the test set it kept 38 of 40 answerable questions, but stopped only 4 of 12 that the pages cannot answer. It stops off-topic questions, not near misses such as "Do weighted blankets help you sleep?". The language model has to catch those. Claude did in the run below; the app's local model has not been measured.

More detail: [evaluation/README.md](evaluation/README.md).

## Written answers, with Claude standing in

December 31, 2026. **This is not the app's Ollama model.** The app's own search, weak-match rule, prompt A and source check were used, and Claude Sonnet 5.6 wrote the replies in a Claude Code session. Other Claude Sonnet 5.6 agents judged each answer against the retrieved passages. **No person judged them.**

Of the 52 test questions, the weak-match rule stopped 6 and 46 went to Claude.

| | 40 questions the pages can answer | 12 they cannot |
|---|---|---|
| Answered | 36 | 0 |
| Judged correct and supported | 36 of 36 | - |
| Judged partly right, or wrong | 0 | - |
| "I'm not sure": weak match | 2 | 4 |
| "I'm not sure": the model said so | 2 | 8 |
| Refused by the source check | 0 | 0 |

- The 4 answerable questions with no answer are misses of the whole system. For the 2 the model declined, search had not put a right passage in the top 5. For the 2 weak matches, it had, and the cut-off stopped them anyway.

**Read these numbers with care.**

- A score of 36 of 36 from a judge that is the same model as the writer may be too generous. The session that ran the test, also Claude, read 10 of the 36 against their cited passages and agreed, and compared the other 26 with the answer points written beforehand. In one, "a latte is a coffee drink" is not stated in the passage.
- This was one run. Claude is a far larger model than `qwen3:4b`, so it says nothing about how well the local model will do.
- It was not one clean API call per question: each writing agent handled 5 or 6 prompts in turn, with the agent's own system prompt around them, and temperature was not set.
- The questions were written by an AI model that had read the passages.

Every question, reply and verdict: [evaluation/results/claude](evaluation/results/claude).

## Tools, approval and MCP

`POST /assistant` lets a model help the person reviewing answers. It can only call six typed functions:

| Reads at once | Saves a proposal; a person must approve |
|---|---|
| `search_passages`, `get_passage`, `list_waiting_answers`, `get_answer` | `propose_correction`, `flag_for_review` |

- Arguments are checked before anything runs, and unknown fields are refused. No tool takes SQL, and no tool approves.
- Proposals are decided once, at `POST /actions/{id}/approve` or `/reject`. There is no web screen for this yet; use `/docs`.
- Every call and decision is logged (`GET /tool-log`).
- The helper's own text is **not** checked against sources.

An MCP server offers `search_passages`, `get_passage` and `list_waiting_answers` over local stdio. It opens no network port. `list_waiting_answers` shows questions people typed, so connect only a client you trust.

```powershell
.venv\Scripts\python -m checked_answers.mcp_server
```

**Planted text (prompt injection).** The tests plant orders in a saved question and in a passage, and use a stand-in model that obeys them. What the code guarantees: an obeying model can at most save a proposal, and a citation to a source that was not found is refused. What it does **not** stop: a planted sentence cited with a real source number is shown as an answer (`tests/test_refusal.py` records this). How often a real model obeys is not measured.

## Measure the model

After Ollama is running, reachable from this Python, and `qwen3:4b` is pulled:

```powershell
.venv\Scripts\python evaluation\measure.py
```

It runs the 52 test questions with both prompts, then the 12 tool tasks and the planted-text cases in [evaluation/model_cases.json](evaluation/model_cases.json), written before any such run. The written answers then need judging by hand ([how](evaluation/README.md)). A firewall or security tool that limits who may use Ollama must allow this Python first.

## Start it

Needs Windows, Python 3.12 and Node 24. The first run installs packages inside this folder.

```powershell
powershell -ExecutionPolicy Bypass -File start.ps1
```

Then open http://127.0.0.1:8000. The interactive API page is at `/docs`.

For written answers, install [Ollama](https://ollama.com) and run `ollama pull qwen3:4b`. On other systems, follow the steps inside `start.ps1`.

Run the tests:

```powershell
.venv\Scripts\python -m pytest -q
```

```powershell
npm --prefix web test
```

## How it fits together

```mermaid
flowchart LR
  Q[Question] --> S[Search by meaning<br>local or Pinecone]
  P[(221 passages from<br>public pages)] --> S
  S -->|weak match| N["I'm not sure"]
  S -->|top 5 passages| M[Local Qwen model<br>through Ollama]
  M --> C{Every cited source<br>was in the results?}
  C -->|yes| A[Answer with sources]
  C -->|no, or model unsure| N
  N --> R[Person reviews]
  A -.-> R
  R --> D[(SQL: every decision)]
  D --> B[Dashboard]
```

Built with FastAPI, Pydantic, SQLAlchemy, sentence-transformers and Vue. The API is in [docs/API.md](docs/API.md), and [EXPLAIN.md](EXPLAIN.md) explains every part in simple English.

## Tests

76 Python tests and 10 web tests passed on December 31, 2026, on one Windows computer. All use stand-in models; one search test over MCP loads the real search model.

## Limits

- The test set is small, and its questions were written by an AI model that had read the passages. Real people may ask differently.
- The checks show that a cited passage was found. They do not prove that the sentence matches the passage.
- No medical expert has reviewed anything here.
- The app refuses email addresses and phone-like numbers. It cannot spot names or health stories, and it saves the questions people ask.
- There is no login. Run it on your own computer, not on the open internet.

## Text sources

NHLBI, CDC and NCCIH pages, reused under their public domain terms. These agencies did not review or endorse this project. Terms, credits and links: [data/README.md](data/README.md).
