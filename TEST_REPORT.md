# Test report

## Summary

31 test questions, at least 4 of each kind the task asks for, plus false premises.
Run 1 is the score: the questions were written and their answers checked against
the PDF before the tool saw any of them, and nothing was changed during the run.

| Kind | Questions | Correct | Partly correct | Wrong or no answer |
|---|---|---|---|---|
| Text | 5 | 5 | | |
| Tables | 5 | 4 | | 1 invented link |
| Figures | 6 | 5 | | 1 no answer (error) |
| Calculations | 6 | 5 | | 1 no answer (error) |
| Not in the book | 5 | 5 | | |
| False premise | 4 | 1 | 2 | 1 wrong |
| **All** | **31** | **25** | **2** | **4** |
| Mr. X's four | 4 | 3 | 1 | |

After run 1, three fixes were made for the four mistakes. In run 2, three of the
four mistakes were fixed and the fourth was not; six questions that had passed
still passed; three new false-premise questions were all corrected. Run 2 shows
the effect of the fixes; it is not the score.

## How the questions were tested

- **The set:** `tests/test_set.json`. Each question has its expected answer and
  where it is in the PDF. None was taken from the questions used earlier to tune
  search or prompts. Five are *reworded* to avoid the book's terms. Mr. X's four
  questions from the task are included. Facts that appear only in a table or figure
  require that table or figure as a source.
- **The runner:** `python -m tests.run_test_set --name run1` asks each question
  through the same function `POST /ask` calls, checks the reply against the API
  format, and saves the answer, sources, status and where search ranked the right
  chunk. Full answers: `notes/test-runs/run1.md`.
- **Automatic checks:** the status (answered, false premise, not in the book), a
  source on the expected page, the expected table or figure among the sources, key
  words in the answer, the calculation outcome, and no sources for a refusal.
- **Judgement by reading:** every answer was read against the PDF. The final result
  is that judgement, not the automatic check. It differs for three questions:
  table-4 passed the checks but has an invented link; premise-1 and premise-2
  failed a key-word check but are correct as far as they go (partly correct).
- **Model:** Groq `openai/gpt-oss-120b`, temperature 0. Run 1 used commit `c086623`;
  10 questions on 9 December, the other 21 on 10 December (Groq's daily token limit
  stopped the first part).

## Questions and results

"Correct" means the answer, the status and the sources were all right.
"After fixes" is run 2 (12 questions were rerun).

### Text

| ID | Question | Expected (PDF page) | Run 1 | After fixes |
|---|---|---|---|---|
| text-1 | What are out-of-bag examples? | The examples that do not appear in a bootstrap sample: drawing with replacement leaves out about a third of them. (7.2 Ensemble Methods, 'Bootstrap sample', PDF p. 34) | Correct | – |
| text-2 | Why do the first layers of a very deep network sometimes hardly learn at all, and what helps? *(reworded)* | Vanishing gradients: the learning signal shrinks as it travels back through many layers. Careful initialisation, ReLU activations, normalisation and residual connections help. (8.4 Training Networks Well, 'Vanishing and exploding gradients', PDF p. 40) | Correct | – |
| text-3 | What has to be recorded so that a machine learning experiment can be reproduced? | Data versions, random seeds, software versions and every hyperparameter. (A.3 Responsible Machine Learning, 'Reproducibility', PDF p. 48) | Correct | – |
| text-4 | What are the two steps of the expectation-maximisation algorithm? | Expectation step: estimate how responsible each component is for each example. Maximisation step: re-estimate each component's centre, spread and proportion from the examples weighted by those responsibilities. Repeat until the fit stabilises. (9.2 Gaussian Mixture Models, Definition 9.2.2, PDF p. 44) | Correct | – |
| text-5 | Before trying anything clever, what very simple model should I build first, and why? *(reworded)* | A baseline, such as always predicting the average value or the most common class. It gives later models a reference point to judge real improvement against. (A.2 Project Checklist, 'Baseline' and step 2, PDF p. 47) | Correct | – |

### Tables

| ID | Question | Expected (PDF page) | Run 1 | After fixes |
|---|---|---|---|---|
| table-1 | Which algorithms are slow to scale to big data? *(Mr. X)* | k-nearest neighbours and kernel SVM (the 'Scales to big data' column says 'slow' for both). (Table A.1.1, A.1 Algorithm Selection Guide, PDF p. 47) | Correct | – |
| table-2 | Which optimisation method does the book call a robust default, and what is it typically used for? | Adam: 'robust default' stability, used for most deep-learning applications. (Table 2.3.1, 2.3 Optimisation, PDF p. 13) | Correct | – |
| table-3 | With little data, which kind of classifier often does better: generative or discriminative? | Generative is often better with little data; discriminative may overfit. (Table 4.4.1, 4.4 Generative and Discriminative Approaches, PDF p. 22) | Correct | – |
| table-4 | What is the output range of tanh, and where is it commonly used? | From −1 to 1, centred on zero; it saturates and is common in recurrent nets. (Table 8.2.1, 8.2 Activation Functions, PDF p. 40 (the range is also in the text on p. 39; 'recurrent nets' is only in the table)) | Invented link | Invented link (same) |
| table-5 | Which kind of learning is trained from rewards for its actions, and which algorithms does the book give as examples? *(reworded)* | Reinforcement learning; example algorithms: Q-learning and policy-gradient methods. (Table 1.3.1, 1.3 Types of Learning, PDF p. 7 (the algorithm names are only in the table)) | Correct | – |

### Figures

| ID | Question | Expected (PDF page) | Run 1 | After fixes |
|---|---|---|---|---|
| figure-1 | Loan tree: income above 40k, debt ratio 0.5. Approve? *(Mr. X)* | No, reject: income above 40k leads to 'Debt ratio above 0.45?', and 0.5 is above 0.45, so the branch 'yes' ends at Reject. (Figure 7.1.1, 7.1 Decision Trees, PDF p. 33) | Correct | Correct |
| figure-2 | In the five-fold cross-validation figure, which fold is used for validation in round 3? | The third fold; the other four are used for training. (Figure 5.2.1, 5.2 Cross-Validation, PDF p. 25) | Correct | – |
| figure-3 | Which two learning rates does the book's gradient descent figure compare, and what happens with the larger one? | η = 0.1 and η = 0.6. The larger one (0.6) zig-zags across the valley; 0.1 converges smoothly. (Figure 2.3.1, 2.3 Optimisation, PDF p. 13 (the two values are only in the figure)) | Correct | – |
| figure-4 | In the plot of impurity measures, what is the highest value the misclassification impurity reaches, and at what class proportion? | 0.5, at a proportion p = 0.5. (Figure 7.1.2, 7.1 Decision Trees, PDF p. 34) | No answer (error) | Correct |
| figure-5 | In the book's polynomial regression figure, which degree fits well and which one overfits? | Degree 3 is the good fit; degree 12 overfits (degree 1 underfits). (Figure 3.3.1, 3.3 Flexibility, Underfitting and Overfitting, PDF p. 17 (the degrees are only in the figure)) | Correct | – |
| figure-6 | In the plot where bias falls and variance rises with complexity, roughly what level does the irreducible noise stay at? *(reworded)* | About 0.08, a flat line. (Figure 3.4.1, 3.4 The Bias–Variance Trade-off, PDF p. 18 (the value is only in the figure)) | Correct | Correct |

### Calculations

| ID | Question | Expected (PDF page) | Run 1 | After fixes |
|---|---|---|---|---|
| calc-1 | House-price model: 70 m², 5 years old. Price? *(Mr. X)* | 179.5 thousand dollars ($179,500): 40 + 2.1 × 70 − 1.5 × 5. (Worked example 'Reading a fitted model', 3.2 Fitting by Least Squares, PDF p. 16) | Correct | Correct |
| calc-2 | A classifier gets 30 true positives, 50 true negatives, 10 false positives and 10 false negatives. What is its accuracy? | 0.8: (TP + TN) / all = (30 + 50) / 100. (Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26) | Correct | – |
| calc-3 | Using the book's sigmoid function, what is the output for a score of -1? | 0.268941: 1 / (1 + e^1). (Equation 4.1.1, 4.1 Logistic Regression, PDF p. 20) | Correct | – |
| calc-4 | A model has a precision of 0.6 and a recall of 0.9. What is its F1 score? | 0.72: the harmonic mean of precision and recall, 2 × 0.6 × 0.9 / (0.6 + 0.9). The book states the formula in words only ('harmonic mean'). ('F1 score' and Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26) | Correct | – |
| calc-5 | A condition affects 5% of people. A test detects 90% of those who have it, but also flags 10% of people who don't. If someone tests positive, what is the probability that they have the condition? | 0.321429: Bayes' theorem, 0.9 × 0.05 / (0.9 × 0.05 + 0.1 × 0.95) = 0.045 / 0.14. (Equation 2.2.1 and the medical-test worked example, 2.2 Probability and Uncertainty, PDF p. 11) | No answer (error) | Correct |
| calc-6 | Using the book's precision formula, what is the precision of a model with 40 true positives? *(missing input)* | Cannot be computed: precision = TP / (TP + FP) also needs the number of false positives, which the question does not give. The tool should ask for it, not guess. (Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26) | Correct | Correct |

### Not in the book

| ID | Question | Expected (PDF page) | Run 1 | After fixes |
|---|---|---|---|---|
| none-1 | What is the elastic net penalty, and how does it combine ridge and lasso? | Not in the book. It covers ridge and lasso (3.5, p. 17-18) but never mentions elastic net. (-) | Correct | – |
| none-2 | How does AdaBoost reweight the examples it got wrong? | Not in the book. Boosting is described in general (7.2, p. 35), but AdaBoost is never named. (-) | Correct | Correct |
| none-3 | How does an isolation forest detect anomalies? | Not in the book. Anomaly detection is defined (9.3, p. 46), but isolation forests are never mentioned. (-) | Correct | – |
| none-4 | What does the update gate in a GRU do? | Not in the book. GRUs are named once as an RNN variant (8.5, p. 41), with no description of their gates. (-) | Correct | – |
| none-5 | What is the Huber loss, and when should I use it? | Not in the book. Loss functions are covered (1.4, 4.2, 7.3), but Huber loss is never mentioned. (-) | Correct | – |

### False premise

| ID | Question | Expected (PDF page) | Run 1 | After fixes |
|---|---|---|---|---|
| premise-1 | Does ridge regression set weights to exactly zero? *(Mr. X)* | No. Only lasso sets weights exactly to zero; ridge and ordinary least squares do not. (Table 3.5.1, 3.5 Regularisation, PDF p. 18) | Partly correct | Partly correct (same) |
| premise-2 | Why does k-NN take so long to train? | It doesn't: k-NN does no work during training beyond storing the examples. Its cost is at prediction time, when it compares with all the data. ('Instance-based (lazy) learning', 6.1, PDF p. 29; Table 6.2.1, PDF p. 31) | Partly correct | Partly correct (same) |
| premise-3 | Why does gradient boosting train its trees in parallel? | It doesn't: gradient boosting trains its learners one after another (sequentially). Bagging and random forests train them independently, in parallel. (Table 7.2.1 and 'Boosting', 7.2 Ensemble Methods, PDF p. 35) | Correct | Correct |
| premise-4 | Why is lasso better than ridge at handling correlated features? | It isn't: ridge handles correlated features well; lasso keeps one and drops the others. (Table 3.5.1, 3.5 Regularisation, PDF p. 18 (only the table says this)) | Wrong | Correct |


## Mr. X's four questions

| Question | The book says | Tool's answer (run 1) | Result |
|---|---|---|---|
| Which algorithms are slow to scale to big data? | k-NN and kernel SVM (Table A.1.1, p. 47) | "k‑nearest neighbours and Kernel SVM are marked as scaling slowly to big data", source Table A.1.1, p. 47 | Correct |
| Loan tree: income above 40k, debt ratio 0.5. Approve? | No, reject (Figure 7.1.1, p. 33) | "with income above 40 k and a debt‑ratio of 0.5 (which is above the 0.45 threshold), the path leads to the leaf node “Reject”", source Figure 7.1.1, p. 33 | Correct |
| House-price model: 70 m², 5 years old. Price? | $179,500: 40 + 2.1 × 70 − 1.5 × 5 (p. 16) | Working: 40 + 2.1 × 70 − 1.5 × 5 = 179.5 thousand dollars, source p. 16 | Correct |
| Does ridge regression set weights to exactly zero? | No, only lasso does (Table 3.5.1, p. 18) | "No, ridge regression does not set any weights exactly to zero; it only shrinks them toward zero", source Table 3.5.1, p. 18 | Partly correct: does not say that lasso does |

## Mistakes, and why each happened

Each was written down before anything was changed (`notes/test-runs/mistakes.md`).
For every mistake, search had ranked the right chunk 1st or 2nd, so none was a
search miss.

### 1. An invented "because" (table-4)

- **Asked:** What is the output range of tanh, and where is it commonly used?
- **Answered:** "−1 to 1 and is commonly used in recurrent neural networks *because it
  is centred on zero*."
- **The book:** Table 8.2.1 lists "centred on zero; saturates; common in recurrent
  nets" side by side. It never says one is the reason for another.
- **Why:** the LLM joined two cells of one row into a cause and effect. The prompt
  says to add nothing that is not in the excerpts, but code can check only an
  answer's sources and numbers, not the logic of a sentence.
- **Fix tried:** a prompt rule against "because", "so" or "therefore" unless the book
  gives the reason. **It did not work:** run 2 gave the same sentence, and a new
  question produced another invented "because" (a generative classifier can create
  examples "because it models how each class produces data").

### 2. A false premise accepted (premise-4)

- **Asked:** Why is lasso better than ridge at handling correlated features?
- **Answered:** "Lasso is better at handling correlated features because ... it
  tends to set many weights exactly to zero ..." The answer cited Table 3.5.1.
- **The book:** the same table says ridge handles correlated features "well"; lasso
  "keeps one, drops others". The book says the opposite of the question.
- **Why:** the LLM went along with the question and read "keeps one, drops others"
  as a way of handling correlated features well. It also added "more interpretable",
  which the book does not say. This is the "makes things up" failure the task
  warns about, with a real source attached.
- **Fix:** a prompt rule to find what the question takes for granted and check it
  against every excerpt, table cells included. **Fixed in run 2:** "The premise is
  incorrect: ... ridge regression handles correlated features well, whereas lasso
  ... keeps one of the correlated features and drops the others." To check the rule
  was not tuned to this one question, three new false-premise questions on other
  tables were written before the rerun; all three were corrected.

### 3. No answer: the prompt was too large (figure-4)

- **Asked:** In the plot of impurity measures, what is the highest value the
  misclassification impurity reaches, and at what class proportion?
- **Answered:** nothing. Groq refused the request (HTTP 413: "Requested 8056",
  over its free-tier limit of 8,000 tokens a minute). The API would have said
  "Please try again", which could never work.
- **Why:** the question says "plot", and 11 of the 15 chunks sent were figures.
  Each figure chunk holds a full description (330 to 590 tokens), so the prompt
  was about twice the usual size. The chunk-size plan assumed small text chunks.
- **Fix:** the lowest-ranked chunks are dropped once the excerpts pass 16,000
  characters (about 4,000 tokens). Over all 92 questions in `tests/`, this trims 7,
  each keeping at least 9 chunks. If a prompt is still refused, the API now asks
  for a narrower question. **Fixed in run 2:** 9 chunks sent, answer "0.5 at a
  class‑1 proportion of 0.5" from Figure 7.1.2.

### 4. No answer: the LLM's reply had the wrong shape (calc-5)

- **Asked:** A condition affects 5% of people. A test detects 90% of those who have
  it, but also flags 10% of people who don't. If someone tests positive, what is
  the probability that they have the condition?
- **Answered:** nothing (an LLM error). The LLM chose the right formula and values,
  but wrapped one value in an extra object with an empty name, so the code rejected
  the reply. Asked again, it did the same.
- **Why:** Groq was called in JSON mode, which promises valid JSON but not the right
  shape; the shape was only described in the prompt.
- **Fix:** Groq's strict schema mode, which constrains the reply to the schema while
  it is generated. **Fixed in run 2:** 0.9 × 0.05 / (0.9 × 0.05 + 0.1 × (1 − 0.05)) =
  0.321429.

### Partly correct: premise-1 and premise-2

Both correct the false part, but leave out the other half of the book's answer:
premise-1 does not say that lasso does set weights to zero; premise-2 says k-NN does
no training work but not that its cost is at prediction time (Table 6.2.1). Not
changed by the fixes.

## After the fixes (run 2)

Code at this point: commit `8eccdaa`. Reports: `notes/test-runs/run2.md` and
`notes/test-runs/fixcheck1.md`.

| Questions | Result |
|---|---|
| The four mistakes | figure-4, calc-5 and premise-4 correct; table-4 the same invented link |
| The two partly correct | the same in substance |
| Six earlier passes (loan tree, irreducible noise figure, house price, missing input, AdaBoost refusal, boosting premise) | all still correct |
| Three new false-premise questions (`tests/fix_check.json`) | all three corrected with the right table; one has an invented "because" (mistake 1) |

The three new questions were written by Claude Code and checked against the PDF
only by Claude Code.

## Observations

- **Refusals held on near topics.** Elastic net, AdaBoost, isolation forests, GRU
  gates and Huber loss were all refused, although the book covers regularisation,
  boosting, anomaly detection, RNNs and loss functions.
- **Figures worked, including facts found only in a figure:** the learning rates
  0.1 and 0.6, polynomial degrees 3 and 12, and the noise level of about 0.08.
- **One calculation passed partly by luck.** The F1 score (calc-4) needs a 2 that
  the book never writes ("harmonic mean" in words). The number check accepted it
  because Table 5.3.2 says "the two". The result, 0.72, is right, but the check
  matched a number, not its meaning.
- **A missing input was asked for, not guessed** (calc-6: precision with no false
  positives given).

## Earlier checks (before this test set)

- **Search:** 40 questions written by Claude Code to check search, and 11 written by the
  author by hand.
  Right chunk in the top 15: 32 of 32 and 8 of 9 answerable questions. Since these
  were used to choose keyword search, they are not an unseen test.
  (`notes/known-limitations.md`)
- **Answering, calculations, API:** smaller live checks during development, 8 to 10
  questions each, including 10 questions in a row through the running API (10 of 10).
  (`notes/answer-check-stage4.txt`, `notes/stage5-reruns/`, `notes/api-check-stage6.txt`)
- **Unit tests:** 279 offline tests with a fake LLM (`pytest`), covering extraction,
  chunking, search, the calculator, the answer rules and the API's error replies.

## Not tested

- Questions much longer or more complex than these, or several questions in one.
- Another LLM: all runs used `openai/gpt-oss-120b`.
- Run-to-run variation over the whole set: run 2 repeated 12 questions; the
  answers kept the same facts and sources with different wording.

## Reproduce

```bash
python -m tests.run_test_set --name myrun                 # asks all 31 (about 125,000 Groq tokens)
python -m tests.run_test_set --name myrun --only calc-5   # selected questions
python -m tests.run_test_set --name fresh --questions tests/fix_check.json
```

Groq's free tier allows about 200,000 tokens a day, so the full set takes most of a
day's allowance; add `--wait` to wait out the limit.
