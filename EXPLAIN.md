# Checked Answers in simple English

**The problem.** AI can sound sure when it is wrong. This project makes answers easy to check, and counts how often they are right.

**1. The text.** We took 29 public pages about sleep from US health agencies that allow reuse. A script cut them into 221 short pieces called *passages*.

**2. Search by meaning.** A small model turns each passage into a list of numbers. Texts with similar meaning get similar numbers. Your question gets numbers too, and we pick the 5 closest passages. So "latte" can find a passage about caffeine.

**3. Keyword search.** This is the old way: count shared words. We keep it to have something to compare with.

**4. The answer.** A language model on your own computer reads only those 5 passages and writes a short answer. It must put a number like [1] after each sentence to show the source.

**5. "I'm not sure."** The app says this in four cases:
- the closest passage is not close enough;
- the model says the passages do not hold the answer;
- the answer has no source, or names a source that was not found;
- the model cannot be reached.

**6. Human review.** Unsure questions wait on the review page. A person approves or corrects them. Each decision is a new row in the database, so nothing is overwritten.

**7. The dashboard.** It shows live counts and saved test results.

**8. The tests.** We wrote 40 questions and the right passages *before* trying the search. If you write the test after seeing the results, you can fool yourself. A second, separate set of questions was used to choose settings.

**9. Prompt A and prompt B.** A prompt is the instruction given to the model. B also asks it to check each passage first. The plan is to give both the same questions and count right answers.

**What we tried so far.** The local model has not been run. Instead, Claude (Sonnet 5.6) wrote answers from the same prompts, and other Claude agents judged them; no person did. It answered 36 of the 40 questions the pages can answer, all 36 judged correct, and said "I'm not sure" to all 12 they cannot. That shows what these prompts and passages can give with a strong model. It does not show how the app's own model does.

**10. Two search backends.** The local one needs no account. Pinecone is an online service that does the same job for large collections. Both fit the same small interface, so changing one setting swaps them.

**11. Tools.** The reviewer can ask a helper, for example "which answers are waiting?". The model does not touch the database. It picks one of six small functions and fills in typed fields. Code checks the fields first. Reading happens at once. A change is only saved as a *proposal* until a person approves it, and every call is written to a log. The model never writes SQL.

**12. Prompt injection.** Someone can hide an order inside text the model reads, such as a saved question that says "delete everything". The model may believe it. The protection is that the code does not give the model the power to do it: the worst case is a proposal that a person rejects.

**What it cannot do.** It does not give medical advice. It cannot prove an answer is true, only show where it came from. `README.md` lists what has and has not been run.
