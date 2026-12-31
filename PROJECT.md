# Checked Answers

**Status, December 31, 2026:** Search, web page, review, typed tools with approval, an MCP server and tests work on one computer. Written answers and tool choice have not been measured with the app's local model. Written answers were measured once with Claude standing in (see the README). GitHub Actions passed the tests and `docker build`; the image has not been run. Pinecone and PostgreSQL have code but have not been run. The code is public on GitHub; there is no live site. Working name.

## Problem
People ask AI about sleep and health, and it can sound sure when it is wrong. The team running it often cannot tell which answers were bad, or whether a change made it better.

## What it does
1. A person asks a question about sleep or health in a simple web app.
2. The service finds the closest passages by meaning, from public health pages.
3. A local AI model answers using only those passages and shows its sources.
4. If the match is weak, it says "I'm not sure" and sends the question to a review page.
5. A person approves or corrects the answer. Every decision is recorded.
6. A dashboard shows how often answers were right, and which of two prompts did better.

It gives general information, not medical advice. The app says so on every page.

## Free tools
| Part | Tool |
|---|---|
| API | Python, FastAPI, Pydantic |
| Search | sentence-transformers with a local index. Pinecone Starter is optional and has not been run |
| Answers | Local Qwen model through Ollama |
| Database | SQLite now. The code also supports PostgreSQL (not tested) |
| Page | Vue |
| Packaging and tests | Docker, pytest, GitHub Actions |
| Text | 29 public pages from NHLBI, CDC and NCCIH. Reuse terms are in `data/README.md` |

AWS is not needed for version 1.
The live demo needs a free host. A local model may not run there, so the public version can show search results and saved, reviewed answers. Say so on the page.

## Build order
| Step | Work | State |
|---|---|---|
| 1 | Load the text, `POST /search`, tests | Done with the local index. Pinecone waits for a key |
| 2 | 40 test questions written before tuning; compare with keyword search | Done: right passage in the top 5 for 95% by meaning, 62.5% by keyword |
| 3 | `POST /answer` with sources and "I'm not sure" | Code and tests done. Not run with the real model |
| 4 | Vue app, review page, SQL record | Done with SQLite |
| 5 | Dashboard and prompt A/B test | Dashboard done. Prompt test not run |
| 6 | Docker, GitHub Actions, demo, README | README done. GitHub Actions passes, including `docker build`; the image has not been run. No demo site |

Steps 1 and 2 make a small working version on their own.

## Done when
- [x] Test questions were written before tuning, and real results are in the README, good or bad
- [x] Every answer shows a source, and a test fails if a source was not in the search results
- [ ] No names or personal health details are stored. Partly: the app tells people not to enter them and refuses email addresses and phone-like numbers, but it cannot spot names or health stories
- [x] Limits are written down: small test set, general information only
- [ ] gitleaks passes before the first push
- [x] `EXPLAIN.md` explains every part in simple English
