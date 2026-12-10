# Test run: fixcheck1

- Model: groq openai/gpt-oss-120b
- Code: commit cce084d (with uncommitted changes to app/ or ingest/)
- Questions: `tests/test_set.json`; runner: `tests/run_test_set.py`
- PASS and FAIL are the runner's automatic checks. They are a first filter, not the final judgement: each answer is read against the PDF.

## Summary

| Group | Passed | Failed | Not run |
|---|---|---|---|
| all | 3 of 3 | 0 | 0 |
| text | 0 of 0 | 0 | 0 |
| table | 0 of 0 | 0 | 0 |
| figure | 0 of 0 | 0 | 0 |
| calculation | 0 of 0 | 0 | 0 |
| not in book | 0 of 0 | 0 | 0 |
| false premise | 3 of 3 | 0 | 0 |
| Mr. X's four | 0 of 0 | 0 | 0 |

## Text


## Table


## Figure


## Calculation


## Not in book


## False premise

### fresh-premise-1 [PASS] (written after run 1)

**Question:** Why do random forests need careful feature scaling?

**Expected:** They don't: the book's guide says random forests (and decision trees) do not need scaling; k-NN, kernel SVM, linear/logistic regression and neural networks do. *(Table A.1.1, A.1 Algorithm Selection Guide, PDF p. 47 ('Needs scaling' column))*

**Answer:**

> The premise is incorrect: the book states that random forests do not require feature scaling. Table A.1.1 lists “Needs scaling = no” for random forests, and the definition describes them as robust and needing little tuning.

- Status: false_premise; sources: p34 text; p35 text; p47 table Table A.1.1
- Search: Table A.1.1 at rank 5 of 15
- Asked 2026-12-10T11:36:34, 16.0 s

### fresh-premise-2 [PASS] (written after run 1)

**Question:** Why does bagging mainly reduce bias?

**Expected:** It doesn't: bagging mainly reduces variance; it is boosting that mainly reduces bias. *(Table 7.2.1 (p. 35), 'Bagging' (p. 34) and 'Boosting' (p. 35), 7.2 Ensemble Methods)*

**Answer:**

> The book states that bagging reduces variance, not bias, so the premise that it mainly reduces bias is incorrect.

- Status: false_premise; sources: p35 table Table 7.2.1; p34 text
- Search: a chunk on page [34, 35] at rank 1 of 15
- Asked 2026-12-10T11:36:50, 28.5 s

### fresh-premise-3 [PASS] (written after run 1)

**Question:** Why can't a generative classifier create new examples?

**Expected:** It can: the book's comparison says a generative model can create new examples, and a discriminative one cannot. *(Table 4.4.1, 4.4 Generative and Discriminative Approaches, PDF p. 22)*

**Answer:**

> The premise is incorrect; the book states that a generative classifier can create new examples because it models how each class produces data.

- Status: false_premise; sources: p22 table Table 4.4.1
- Search: Table 4.4.1 at rank 1 of 15
- Asked 2026-12-10T11:37:19, 14.5 s
