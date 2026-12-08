# Known limitations: search (9 December 2026)

Facts for `README.md` and `TEST_REPORT.md`. Measured with the 40 questions in
`tests/retrieval_questions.json`; full output in `retrieval-hybrid.md`.

## Two questions still miss the top 8

Both are in the top 15.

| Question | Expected | Rank | Embeddings alone | Keywords alone | Words shared with the right chunk |
|---|---|---|---|---|---|
| Why might a model do brilliantly on examples it has already seen but badly on fresh ones? | Definition 3.3.1 (Overfitting), page 16 | 12 | 22 | 18 | a, but, it, model, on |
| How are the parameters changed at each step downhill? | Equation 2.3.1 (gradient descent), page 13 | 14 | 19 | 39 | step, the |

Both are reworded so that they avoid the book's own terms. Keyword search has
little to match, and the embeddings alone ranked them low.

## Keyword search does not match plurals

There is no stemming, so "parameter" and "parameters" are different words to the
keyword half of the search. The embeddings are not affected in the same way. Left
alone for now: adding it after seeing the results above would be tuning to them.
