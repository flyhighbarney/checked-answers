# Checked Answers

A small demo of AI answers you can check. It covers sleep and health.

It finds passages by meaning in 29 public pages, answers only from those passages, and shows them. When it cannot, it says "I'm not sure" and saves the question for a person to review. A dashboard shows the measured quality.

**General information, not medical advice.** Do not enter personal health details.

## What works today

| Part | State |
|---|---|
| Search by meaning, keyword search | Works, measured below |
| Web page: ask, review, dashboard | Works, checked in a browser on desktop and phone sizes |
| Reviews saved in SQL (SQLite) | Works |
| Answers written by the local Qwen model | Code and tests are ready, but **it has not run with the real model yet**. Until Ollama is reachable, the app says "I'm not sure" and shows the passages |
| Prompt A against prompt B | Script is ready, **not measured yet** |
| Pinecone | Code is ready and tested with a stand-in. **Never run against the real service** |
| PostgreSQL | Supported in the code, **not tested** |
| Dockerfile and GitHub Actions | Written, **never run** |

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

**Saying "not sure" from the search score alone is weak.** The cut-off (0.34) was chosen on 20 separate questions. On the test set it kept 38 of 40 answerable questions, but stopped only 4 of 12 that the pages cannot answer. It stops off-topic questions, not near misses such as "Do weighted blankets help you sleep?". The language model has to catch those, and that is not measured yet.

More detail: [evaluation/README.md](evaluation/README.md).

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

## Limits

- The test set is small, and its questions were written by an AI model that had read the passages. Real people may ask differently.
- The checks show that a cited passage was found. They do not prove that the sentence matches the passage.
- No medical expert has reviewed anything here.
- The app refuses email addresses and phone-like numbers. It cannot spot names or health stories, and it saves the questions people ask.
- There is no login. Run it on your own computer, not on the open internet.

## Text sources

NHLBI, CDC and NCCIH pages, reused under their public domain terms. These agencies did not review or endorse this project. Terms, credits and links: [data/README.md](data/README.md).
