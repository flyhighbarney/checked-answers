# How quality is measured

| File | What it is |
|---|---|
| `questions.json` | 40 test questions with expected passages, 12 the pages cannot answer, and 20 separate development questions |
| `check_questions.py` | Checks the counts and passage ids |
| `run_search.py` | Meaning against keyword, saved in `results/search.json` |
| `choose_threshold.py` | Chooses the "not sure" cut-off on the development questions only, saved in `results/threshold.json` |
| `run_prompts.py` | Prompt A against prompt B with the local model. **Not measured** |
| `run_claude.py` | Written answers with Claude standing in for the local model, prompt A only, saved in `results/claude/`: `asked.json` (questions, retrieved passages, prompt), `answers.json` (replies and source check), `judgements.json`, `summary.json` |
| `model_cases.json`, `run_tools.py` | Tool choice and planted text with the local model. **Not measured** |
| `measure.py` | Runs `run_prompts.py`, then `run_tools.py` |

**Order of work.** The questions were written from the passages by an AI model that had no access to search results, then checked against the text and committed. The first search run came after that commit. The git history shows this.

**Words used**
- *Right passage*: a passage listed in `expected`, meaning it answers the question by itself.
- *Top 5*: at least one right passage is in the first five results.
- *MRR*: 1 divided by the place of the first right passage, averaged. A miss counts as 0.
- *Bootstrap range*: how much the gap moves when the 40 questions are drawn again at random 10,000 times.

**How prompt answers will be judged.** For a question the pages cannot answer, only "not sure" is right. Other answers are read against the written answer points, without showing which prompt wrote them. The result file records who judged them.

**The Claude run.** `run_claude.py prepare` was committed, with the retrieved passages, before any answer was written. Writers got one file per question under a random number, holding only the app's prompt. Judges got the passages, question and answer. Their transcripts were checked: each opened only the files it was given (judges also the rubric). The rubric is in `judgements.json`. Running it again needs a Claude Code session, and replies will differ.
