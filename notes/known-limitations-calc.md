# Known limitations: calculations (9 December 2026)

Facts for `README.md` and `TEST_REPORT.md`. Each was checked with a made-up LLM reply
(no tokens), not seen in a live run.

## How inputs are checked

The LLM labels each value in a calculation:

- **input**: it describes the case the question asks about (a house's area and age, a score, a prevalence);
- **constant**: it belongs to the book's formula or model (an intercept, a weight, a test's detection rates).

Code then checks:

- An input must appear in the question.
- An input may come from the book only when the question explicitly refers to the book's
  example ("the book's example house", "in the worked example", "the medical-test example").
- If neither holds, the user is asked for the value instead of getting a number.
- A missing or unknown label counts as an input, the stricter choice.

## Weak points

1. **An input wrongly labelled "constant" is not caught.** The check trusts the label. If the
   LLM calls the house's area a constant and takes the example's 100 m^2, a question such
   as "What would a 15-year-old house cost?" gets an answer that silently assumes 100 m^2.
   The working shows "area = 100 (from the book)", so a careful reader can see it, but the
   code does not stop it. Test: `test_known_weakness_an_input_labelled_constant_is_not_caught`.
2. **An input typed straight into the formula is not caught either.** Example:
   `40 + 2.1 * 100 - 1.5 * age`. A number typed into the formula has no label. It only has
   to appear in a cited chunk, and 100 does. This gave 227.5 for "a 15-year-old house".
   The rules tell the LLM to put no other numbers in the formula, but the live LLM has
   typed in the book's constants (40, 2.1, 1.5) before, so the rule is not always followed.
3. **Only the word "example" counts as an explicit reference.** "What does the model predict
   for house 1 in Table 1.2.1?" is asked for the area, although the table gives it (82).
   This is deliberate: when in doubt, ask.
4. **A book value that happens to equal the user's number passes as "from your question".**
   The check compares numbers, not meanings. If the question says "20 years" and the LLM
   uses the 20 from somewhere else, the check cannot tell.

All of these rely on the LLM following the rules. The working lists every value and
where it came from, so the user can check it.
