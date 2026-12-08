# Known limitations: search (9 December 2026)

Facts for `README.md` and `TEST_REPORT.md`. All figures are for commit `867aee3`.

## The two question sets side by side

| | Claude Code's questions | Owner's new questions |
|---|---|---|
| File | `tests/retrieval_questions.json` | `tests/owner_questions.json` |
| Answerable questions | 32 | 9 |
| Raw output | `retrieval-hybrid.md` | `owner-questions-run.txt` |
| Written | before keyword search was added; also used to decide to add it | after it was added; run once, nothing changed first |

Right chunk found, embeddings only → app (keywords and fetch by number):

| Cut-off | Claude Code's questions | Owner's new questions |
|---|---|---|
| Top 1 | 19 → 21 | 3 → 4 |
| Top 3 | 22 → 26 | 6 → 5 |
| **Top 8** | **25 → 30** | **7 → 7** |
| Top 15 | 28 → 32 | 8 → 8 |

With keywords, the top 8 went from 25 to 30 on Claude Code's questions but stayed
at 7 on the new ones. The first set was used to choose keyword search, so its gain
overstates what to expect on unseen questions. Nine questions are too few to say
how large the real gain is, or whether there is one. No new question named a table,
figure, equation or exercise number, so fetch by number was not tested by them.

The owner chose to keep keyword search and make no more search changes for now.

## Known misses (outside the top 8)

Causes are the likely ones, from reading the chunks and ranks. They have not been
tested by changing anything.

| Question | Expected | Embeddings only → app | Words shared with the right chunk | Likely cause |
|---|---|---|---|---|
| Why might a model that worked well at launch slowly get worse months later? | Data drift, page 8 | 2 → **19** | a, model | Almost no shared words, so chunks matching the question's common words moved above it. The chunk says "models", which does not match "model". |
| Why would we deliberately silence some neurons at random while a network is learning? | Definition 8.4.1 (Dropout), page 41 | 10 → **15** | a, is, network | The book says "units" and "randomly"; the question says "neurons" and "random". Chunks about neurons rank higher. |
| Why might a model do brilliantly on examples it has already seen but badly on fresh ones? | Definition 3.3.1 (Overfitting), page 16 | 22 → **12** | a, but, it, model, on | Reworded to avoid the book's terms. |
| How are the parameters changed at each step downhill? | Equation 2.3.1 (gradient descent), page 13 | 19 → **14** | step, the | The book says "weights", not "parameters". |

The first two are from the owner's questions, the last two from Claude Code's. All
but data drift are in the top 15. For data drift, the first chunk returned (the
project checklist) does mention monitoring "for drift" and retraining, but does not
explain what data drift is.

## Keyword search does not match plurals

There is no stemming, so "parameter" and "parameters" are different words to the
keyword half of the search ("random" and "randomly" too). The embeddings are not
affected in the same way. Common words such as "why" and "the" are not removed
either. Left alone: changing these after seeing the results above would be tuning
to them.
