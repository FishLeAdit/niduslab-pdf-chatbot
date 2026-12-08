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
