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
- **Fix:** none decided yet.
