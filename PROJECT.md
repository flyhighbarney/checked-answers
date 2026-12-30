# Checked Answers

**Status:** Designing. Nothing is built yet. Written December 30, 2026. Working name.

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
| Search | sentence-transformers and Pinecone Starter (free; it blocks at the limit instead of billing) |
| Answers | Local Qwen model through Ollama |
| Database | PostgreSQL (local in Docker, or a free Supabase project) |
| Page | Vue |
| Packaging and tests | Docker, pytest, GitHub Actions |
| Text | Public health pages, such as MedlinePlus. Check the reuse terms of each source first |

AWS is not needed for version 1.
The live demo needs a free host. A local model may not run there, so the public version can show search results and saved, reviewed answers. Say so on the page.

## Build order
| Step | Work | What it proves |
|---|---|---|
| 1 | Load the text, store it in Pinecone, `POST /search`, tests | Working vector search with FastAPI |
| 2 | 40 test questions written before tuning; compare with keyword search | A real, measured result |
| 3 | `POST /answer` with sources and "I'm not sure" | RAG |
| 4 | Vue app, review page, PostgreSQL record | Full stack |
| 5 | Dashboard and prompt A/B test | AI evaluation |
| 6 | Docker, GitHub Actions, demo, README | Published project |

Steps 1 and 2 make a small working version on their own.

## Done when
- [ ] Test questions were written before tuning, and real results are in the README, good or bad
- [ ] Every answer shows a source, and a test fails if a source was not in the search results
- [ ] No names or personal health details are stored; the app tells people not to enter them
- [ ] Limits are written down: small test set, general information only
- [ ] gitleaks passes before the first push
- [ ] `EXPLAIN.md` explains every part in simple English
