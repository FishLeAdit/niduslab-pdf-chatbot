# Mistakes found by the Stage 7 test set

Each mistake is written down before anything is changed to fix it. The cause is
from the run's record: the answer, the chunks the LLM cited, and where search
ranked the right chunk (`run1.json`, field `search`). The runner's own PASS/FAIL
is only a first filter; the owner decides what counts as a mistake.

## 1. table-4: a link the book does not make (run 1, 9 December)

- **Question:** What is the output range of tanh, and where is it commonly used?
- **Answer:** "The tanh activation function outputs values in the range −1 to 1 and is
  commonly used in recurrent neural networks because it is centred on zero."
- **Book:** Table 8.2.1 (PDF p. 40), row tanh: output range "−1 to 1"; notes "centred on
  zero; saturates; common in recurrent nets". The three notes are listed side by side;
  the book never says one is the reason for another.
- **Runner verdict:** PASS (range, "recurrent" and Table 8.2.1 all present). Counted as a
  mistake by the owner.
- **Where it went wrong:** answering, not search. Table 8.2.1 was ranked 2nd of 15 and
  was cited. The LLM joined two cells of one row with "because". Rule 1 of the prompt
  says to add nothing from its own knowledge, but nothing in code can check the wording
  of a sentence, only its numbers (calculations) and its sources.
- **Why it matters:** a reader would believe the book gives this reason. The facts and
  the source are right; the connection between them is made up.
- **Fix tried (10 December):** rule 1 of the prompt now says not to join facts with "because", "so" or "therefore" unless an excerpt gives that reason.
- **Result: not fixed.** Run 2 gave the same sentence ("because its output is centred on zero"). A new question (fresh-premise-3, `fixcheck1.md`) also produced a link the book does not make: a generative classifier can create new examples "because it models how each class produces data" (Table 4.4.1 lists these in separate rows; the definition on p. 22 does not link them). The rule was kept, since the false-premise results below were measured with it; this stays a known weak point.

## 2. premise-4: a false premise accepted, against the book's own table (run 1, 10 December)

- **Question:** Why is lasso better than ridge at handling correlated features?
- **Answer:** "Lasso is better at handling correlated features because, unlike ridge, it tends
  to set many weights exactly to zero. When features are strongly correlated, lasso keeps
  only one of them and drops the others, performing automatic feature selection and
  yielding a simpler, more interpretable model. Ridge, on the other hand, shrinks all
  correlated weights smoothly toward zero but rarely eliminates any of them."
- **Book:** Table 3.5.1 (PDF p. 18), row "Handles correlated features": ridge = "well",
  lasso = "keeps one, drops others". The book says the opposite of the question.
- **Runner verdict:** FAIL (status "answered", expected "false_premise").
- **Where it went wrong:** answering, not search. Table 3.5.1 was ranked 1st of 15 and
  was cited. The LLM went along with the question's claim and read "keeps one, drops
  others" as a way of handling correlated features well. It also added things the book
  does not say: "more interpretable", and ridge "rarely" eliminates weights (the table
  says ridge never sets weights exactly to zero).
- **Why it matters:** this is the "makes things up" failure from the task: a wrong
  claim, presented with a correct-looking source. A reader who checks the source page
  would find the table contradicts the answer.
- **Fix tried (10 December):** rule 3 of the prompt now says to find what the question claims or takes for granted, check it against every excerpt including table cells, and not to stretch an excerpt to fit the claim.
- **Result: fixed in run 2.** "The premise is incorrect: according to the book, ridge regression handles correlated features well, whereas lasso regression keeps one of the correlated features and drops the others." To check that the rule is not tuned to this one question, 3 new false-premise questions were written before the run, each on a different table row (`tests/fix_check.json`): all 3 were corrected with the right source (`fixcheck1.md`). premise-3 still passes.

## 3. figure-4: the prompt was too large for Groq's free tier (run 1, 10 December)

- **Question:** In the plot of impurity measures, what is the highest value the
  misclassification impurity reaches, and at what class proportion?
- **Answer:** none. Groq refused the request: HTTP 413, "Request too large … on tokens
  per minute (TPM): Limit 8000, Requested 8056". The API would return 502 with "The
  language model failed to give a usable answer. Please try again", but trying again
  can never work: the same question builds the same prompt.
- **Where it went wrong:** prompt size. The question says "plot", and 11 of the 15 chunks
  sent were figures. Figure chunks carry the full vision description (330 to 590 tokens
  each, written in Stage 2 to keep every label and value), so this prompt was about
  7,000 tokens (characters ÷ 4) against a median of about 3,500 for the 31 questions.
  The chunk-size reasoning (`notes/chunk-size.md`) assumed about 1,700 tokens for 15
  chunks, which holds for text chunks but not for many figures at once. figure-6 had
  almost the same size (about 7,000) and passed, so it was close to failing too.
  Figure 7.1.2, the right chunk, was ranked 1st.
- **Fix (10 December):** `app/answer.py` drops the lowest-ranked chunks until the excerpts fit in 16,000 characters (about 4,000 tokens). The best chunk, and section formulas added for a worked example, always stay. Over the 92 questions in `tests/` this trims 7, each keeping at least 9 chunks. If the provider still refuses a prompt as too large, the API now says to ask a narrower question instead of "try again".
- **Result: fixed in run 2.** 9 chunks were sent, Figure 7.1.2 first: "The misclassification impurity reaches a maximum of 0.5 at a class‑1 proportion of 0.5." figure-6 (10 chunks sent) still passes.

## 4. calc-5: the LLM's reply had the wrong shape (run 1, 10 December; reproduced)

- **Question:** A condition affects 5% of people. A test detects 90% of those who have
  it, but also flags 10% of people who don't. If someone tests positive, what is the
  probability that they have the condition?
- **Answer:** none: an LLM error, so the API would return 502 "Please try again".
- **What the LLM sent:** a correct plan, the right formula
  `(sens * prev) / (sens * prev + fpr * (1 - prev))` and the right values, but the third
  value was wrapped in an extra object with an empty name:
  `{"": {"name": "fpr", "meaning": "false positive rate of the test", "role": "input", "value": 0.1}}`.
  The code checks every value's shape and rejected the reply, as designed.
- **Reproduced:** asked once more on 10 December (temperature 0): the same malformed
  third value, so trying again does not help.
- **Where it went wrong:** the reply format. Groq is called in JSON mode, which only
  ensures the reply is valid JSON; the schema is described in the prompt, but nothing
  enforces it. Groq's structured-outputs page (read 10 December) lists strict
  schema mode as supported for `openai/gpt-oss-120b`; `app/llm.py` does not use it
  (its comment says strict mode works only on some models, so JSON mode was chosen to
  work on every model).
- **Fix (10 December):** `app/llm.py` uses Groq's strict schema mode for the models Groq lists (`openai/gpt-oss-20b`, `openai/gpt-oss-120b`), so the reply is constrained to the schema while it is generated; the schema is no longer repeated in the prompt. Other Groq models keep JSON mode. The code still checks every reply.
- **Result: fixed in run 2.** 0.321429, with the working shown. calc-1, calc-6 and the other 12 questions of run 2 and the fix check all replied in the right shape.

## Partly correct (owner's decision, 10 December): right but incomplete

- **premise-1 (Mr. X's ridge question):** "No, ridge regression does not set any weights
  exactly to zero; it only shrinks them toward zero." Correct, with Table 3.5.1 cited,
  but it does not say that lasso does, which the task's expected answer includes ("No,
  only lasso does"). Runner: FAIL (lacks "lasso").
- **premise-2:** "The premise is incorrect: … k‑NN does not require any real training
  work—it simply stores the training examples … training is fast, not slow." Correct,
  with pages 29 and 31 cited, but it does not say that the cost moves to prediction
  time. Runner: FAIL (lacks "predict").

Run 2: both unchanged in substance. premise-1 gave the same answer; premise-2 now says training effort is "negligible" (no longer "fast") but still does not mention prediction cost.

## Seen in passing (not failures)

- **calc-4 passed by luck in one step.** The F1 formula `2 × precision × recall /
  (precision + recall)` needs a 2 that the book never writes. The number check accepted
  it because Table 5.3.2 says "Balance of the two", and "two" counts as 2. The result
  (0.72) is right, but the check matched a number, not its meaning (weak point 4 in
  `notes/known-limitations-calc.md`).
- **Before the run, Claude Code predicted calc-4 would be refused** for that missing 2.
  The prediction was wrong, for the reason above.
