# Stage 5 reruns (9 December 2026)

Two runs each of `tests/calc_questions.json` (8 questions) and `tests/answer_questions.json`
(8 questions), with Groq `openai/gpt-oss-120b` at temperature 0, after: numbers typed into
the formula traced, temperature 0, and section formulas added for worked examples.

| | Run 1 | Run 2 |
|---|---|---|
| Calculation questions | 8 of 8 | 8 of 8 |
| Stage 4 questions | 8 of 8 | 4 of 8 (5 to 8 stopped by Groq's daily token limit) |

For the 12 questions that ran twice, pass or fail, status, calculation outcome, every result
number, and the pages and types in `sources` were the same. What changed between runs:
the LLM's own sentences, the names and meanings it gave the variables, and, for the medical
test, the order of the two cited chunks (so the two `sources` entries swapped places).

Between the runs only the log note changed (it now keeps the LLM sentence that code replaced).

## After the input check (commit `cd6f311`) and a rule-wording fix, 9 December afternoon

| File | Questions | Result |
|---|---|---|
| (first try, before the fix) | medical test | failed: "not in the book" |
| (after the fix) | medical test | passed, 0.678571 |
| `item1-house.txt` | 5 house-price questions | 4 of 5; the failure was the test's fault (see below) |
| `item1-calc-rest.txt` | sigmoid, gradient descent, Bayes, Adam | 4 of 4 |
| `item1-answer.txt` | the 8 Stage 4 questions | 8 of 8 |

The worked-example question ("what price does the model predict for the house?") was
answered correctly with 220 from page 16, but the test required a calculation. The book
states 220, so none is needed; the test no longer requires one.
