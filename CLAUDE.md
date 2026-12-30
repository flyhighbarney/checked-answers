# Checked Answers: build brief
Written December 30, 2026. This is the original brief; the current state and plan are in `PROJECT.md`.

## Purpose
A small, honest demo of checked AI answers: search by meaning, answers with sources, human review, and measured quality.

## Privacy
Keep every file, commit message, sample record and page about the project only. No personal details of the owner: no name, school, employer, job search, contact details or private folder paths. Use a neutral git author for this repository (`git config user.name "Checked Answers"`, `user.email "noreply@example.com"`), set locally, not globally.

## How to work
The main session leads. Use Sonnet subagents (Agent tool, `model: "sonnet"`) for separate parts, after the lead has fixed the API contract and data shapes. Suggested split: (a) text loading and search, (b) Vue app, (c) test questions and evaluation. Two agents never edit the same files. The lead reviews and runs their work before accepting it.

## Version 1, in order; each step works before the next
1. Load a small set of public health pages on sleep and health. Check and record reuse terms first; some MedlinePlus content is licensed and may not be reused. FastAPI `POST /search` by meaning with sentence-transformers. Two search backends behind one small interface: a local one that needs no account, and Pinecone Starter.
2. Write and commit 40 test questions with expected passages BEFORE tuning. Compare with keyword search (top 5). Save real results, good or bad.
3. `POST /answer`: local Qwen model through Ollama, only from found passages, with sources, and "I'm not sure" when the match is weak. A test fails if a cited source was not in the search results.
4. Vue page: ask, see sources, and a review page to approve or correct answers. Every decision is recorded in SQL.
5. Dashboard: how often answers were right, and a comparison of two prompts.
6. pytest, GitHub Actions workflow, Dockerfile, README (diagram, measured results, limits) and a short `EXPLAIN.md` in simple English.

If time is short, finish steps 1 to 3 properly before adding more.

## Machine facts (checked December 30, 2026)
- Windows 11, Python 3.14.4, Node 24.15, RTX 4060 laptop GPU with 8 GB. Check that ML packages have wheels for Python 3.14; if not, use an older Python in a virtual environment.
- Docker is not installed. Use SQLite locally with code that also supports PostgreSQL. Say the Dockerfile is untested unless CI builds it.
- `ollama list` failed with a socket permission error on port 11434. Find out why first; do not change system settings without asking.
- Keep models and data on Z:, not E:.

## Rules
- Truth only. No invented results, users, medical accuracy or live site.
- General information, not medical advice: say so on every page. Tell people not to enter personal health details, and store none.
- Free tools only. Do not create accounts, enter payment details or install system software. The owner makes the free Pinecone account and puts the key in `.env` (kept in `.gitignore`). Do not wait for it, and do not claim Pinecone was used until it has run.
- `git init` and commit locally in small steps. Do NOT push, publish or deploy until the owner says so. Run gitleaks before any push.
- Work only in this folder.
- Short commands; long jobs in the background.
- Short messages, simple English, questions in one numbered list with suggested answers.

## Done when
One command starts the app, tests pass, real search results are in the README, the page was opened and checked on screen, and `PROJECT.md` matches what truly works. Finish with a short report: what works, what does not and the measured numbers.
