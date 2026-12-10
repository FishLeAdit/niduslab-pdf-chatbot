# Test run: run2

- Model: groq openai/gpt-oss-120b
- Code: commit cce084d (with uncommitted changes to app/ or ingest/)
- Questions: `tests/test_set.json`; runner: `tests/run_test_set.py`
- PASS and FAIL are the runner's automatic checks. They are a first filter, not the final judgement: each answer is read against the PDF.

## Summary

| Group | Passed | Failed | Not run |
|---|---|---|---|
| all | 10 of 31 | 2 | 19 |
| text | 0 of 5 | 0 | 5 |
| table | 1 of 5 | 0 | 4 |
| figure | 3 of 6 | 0 | 3 |
| calculation | 3 of 6 | 0 | 3 |
| not in book | 1 of 5 | 0 | 4 |
| false premise | 2 of 4 | 2 | 0 |
| Mr. X's four | 2 of 4 | 1 | 1 |

## Text

### text-1 [NOT RUN]

**Question:** What are out-of-bag examples?

**Expected:** The examples that do not appear in a bootstrap sample: drawing with replacement leaves out about a third of them. *(7.2 Ensemble Methods, 'Bootstrap sample', PDF p. 34)*

### text-2 [NOT RUN] (reworded)

**Question:** Why do the first layers of a very deep network sometimes hardly learn at all, and what helps?

**Expected:** Vanishing gradients: the learning signal shrinks as it travels back through many layers. Careful initialisation, ReLU activations, normalisation and residual connections help. *(8.4 Training Networks Well, 'Vanishing and exploding gradients', PDF p. 40)*

### text-3 [NOT RUN]

**Question:** What has to be recorded so that a machine learning experiment can be reproduced?

**Expected:** Data versions, random seeds, software versions and every hyperparameter. *(A.3 Responsible Machine Learning, 'Reproducibility', PDF p. 48)*

### text-4 [NOT RUN]

**Question:** What are the two steps of the expectation-maximisation algorithm?

**Expected:** Expectation step: estimate how responsible each component is for each example. Maximisation step: re-estimate each component's centre, spread and proportion from the examples weighted by those responsibilities. Repeat until the fit stabilises. *(9.2 Gaussian Mixture Models, Definition 9.2.2, PDF p. 44)*

### text-5 [NOT RUN] (reworded)

**Question:** Before trying anything clever, what very simple model should I build first, and why?

**Expected:** A baseline, such as always predicting the average value or the most common class. It gives later models a reference point to judge real improvement against. *(A.2 Project Checklist, 'Baseline' and step 2, PDF p. 47)*


## Table

### table-1 [NOT RUN] (mr-x)

**Question:** Which algorithms are slow to scale to big data?

**Expected:** k-nearest neighbours and kernel SVM (the 'Scales to big data' column says 'slow' for both). *(Table A.1.1, A.1 Algorithm Selection Guide, PDF p. 47)*

### table-2 [NOT RUN]

**Question:** Which optimisation method does the book call a robust default, and what is it typically used for?

**Expected:** Adam: 'robust default' stability, used for most deep-learning applications. *(Table 2.3.1, 2.3 Optimisation, PDF p. 13)*

### table-3 [NOT RUN]

**Question:** With little data, which kind of classifier often does better: generative or discriminative?

**Expected:** Generative is often better with little data; discriminative may overfit. *(Table 4.4.1, 4.4 Generative and Discriminative Approaches, PDF p. 22)*

### table-4 [PASS]

**Question:** What is the output range of tanh, and where is it commonly used?

**Expected:** From −1 to 1, centred on zero; it saturates and is common in recurrent nets. *(Table 8.2.1, 8.2 Activation Functions, PDF p. 40 (the range is also in the text on p. 39; 'recurrent nets' is only in the table))*

**Answer:**

> The tanh activation function outputs values from –1 to 1, and it is commonly used in recurrent neural networks because its output is centred on zero.

- Status: answered; sources: p40 table Table 8.2.1; p39 text
- Search: Table 8.2.1 at rank 2 of 15
- Asked 2026-12-10T11:30:32, 1.7 s

### table-5 [NOT RUN] (reworded)

**Question:** Which kind of learning is trained from rewards for its actions, and which algorithms does the book give as examples?

**Expected:** Reinforcement learning; example algorithms: Q-learning and policy-gradient methods. *(Table 1.3.1, 1.3 Types of Learning, PDF p. 7 (the algorithm names are only in the table))*


## Figure

### figure-1 [PASS] (mr-x)

**Question:** Loan tree: income above 40k, debt ratio 0.5. Approve?

**Expected:** No, reject: income above 40k leads to 'Debt ratio above 0.45?', and 0.5 is above 0.45, so the branch 'yes' ends at Reject. *(Figure 7.1.1, 7.1 Decision Trees, PDF p. 33)*

**Answer:**

> According to the decision tree, an applicant with income above 40 k and a debt‑ratio of 0.5 follows the path Income yes → Debt‑ratio yes, which leads to the leaf node “Reject”.

- Status: answered; sources: p33 figure Figure 7.1.1
- Search: Figure 7.1.1 at rank 1 of 15
- Asked 2026-12-10T11:30:34, 25.2 s

### figure-2 [NOT RUN]

**Question:** In the five-fold cross-validation figure, which fold is used for validation in round 3?

**Expected:** The third fold; the other four are used for training. *(Figure 5.2.1, 5.2 Cross-Validation, PDF p. 25)*

### figure-3 [NOT RUN]

**Question:** Which two learning rates does the book's gradient descent figure compare, and what happens with the larger one?

**Expected:** η = 0.1 and η = 0.6. The larger one (0.6) zig-zags across the valley; 0.1 converges smoothly. *(Figure 2.3.1, 2.3 Optimisation, PDF p. 13 (the two values are only in the figure))*

### figure-4 [PASS]

**Question:** In the plot of impurity measures, what is the highest value the misclassification impurity reaches, and at what class proportion?

**Expected:** 0.5, at a proportion p = 0.5. *(Figure 7.1.2, 7.1 Decision Trees, PDF p. 34)*

**Answer:**

> The misclassification impurity reaches a maximum of 0.5 at a class‑1 proportion of 0.5.

- Status: answered; sources: p34 figure Figure 7.1.2
- Search: Figure 7.1.2 at rank 1 of 9
- Asked 2026-12-10T11:30:59, 45.7 s

### figure-5 [NOT RUN]

**Question:** In the book's polynomial regression figure, which degree fits well and which one overfits?

**Expected:** Degree 3 is the good fit; degree 12 overfits (degree 1 underfits). *(Figure 3.3.1, 3.3 Flexibility, Underfitting and Overfitting, PDF p. 17 (the degrees are only in the figure))*

### figure-6 [PASS] (reworded)

**Question:** In the plot where bias falls and variance rises with complexity, roughly what level does the irreducible noise stay at?

**Expected:** About 0.08, a flat line. *(Figure 3.4.1, 3.4 The Bias–Variance Trade-off, PDF p. 18 (the value is only in the figure))*

**Answer:**

> The irreducible noise remains roughly constant at an error level of about 0.08.

- Status: answered; sources: p18 figure Figure 3.4.1
- Search: Figure 3.4.1 at rank 1 of 10
- Asked 2026-12-10T11:31:45, 43.8 s


## Calculation

### calc-1 [PASS] (mr-x)

**Question:** House-price model: 70 m², 5 years old. Price?

**Expected:** 179.5 thousand dollars ($179,500): 40 + 2.1 × 70 − 1.5 × 5. *(Worked example 'Reading a fitted model', 3.2 Fitting by Least Squares, PDF p. 16)*

**Answer:**

> We apply the linear regression model from the book (intercept 40, weight 2.1 per m², weight −1.5 per year) to the given house.
> 
> Formula: predicted price = intercept + weight_area × area + weight_age × age
> Values:
> - intercept = 40 (model intercept; from the book)
> - weight_age = −1.5 (weight for age (thousand dollars per year); from the book)
> - age = 5 (age in years; from your question)
> - weight_area = 2.1 (weight for area (thousand dollars per square metre); from the book)
> - area = 70 (area in square metres; from your question)
> Working: 40 + 2.1 × 70 + (−1.5) × 5 = 179.5
> Result: predicted price = 179.5 thousand dollars

- Status: answered; sources: p16 text
- Calculation: computed
- Search: a chunk on page [16] at rank 1 of 15
- Asked 2026-12-10T11:32:29, 29.6 s

### calc-2 [NOT RUN]

**Question:** A classifier gets 30 true positives, 50 true negatives, 10 false positives and 10 false negatives. What is its accuracy?

**Expected:** 0.8: (TP + TN) / all = (30 + 50) / 100. *(Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26)*

### calc-3 [NOT RUN]

**Question:** Using the book's sigmoid function, what is the output for a score of -1?

**Expected:** 0.268941: 1 / (1 + e^1). *(Equation 4.1.1, 4.1 Logistic Regression, PDF p. 20)*

### calc-4 [NOT RUN]

**Question:** A model has a precision of 0.6 and a recall of 0.9. What is its F1 score?

**Expected:** 0.72: the harmonic mean of precision and recall, 2 × 0.6 × 0.9 / (0.6 + 0.9). The book states the formula in words only ('harmonic mean'). *('F1 score' and Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26)*

### calc-5 [PASS]

**Question:** A condition affects 5% of people. A test detects 90% of those who have it, but also flags 10% of people who don't. If someone tests positive, what is the probability that they have the condition?

**Expected:** 0.321429: Bayes' theorem, 0.9 × 0.05 / (0.9 × 0.05 + 0.1 × 0.95) = 0.045 / 0.14. *(Equation 2.2.1 and the medical-test worked example, 2.2 Probability and Uncertainty, PDF p. 11)*

**Answer:**

> Using Bayes’ theorem (Equation 2.2.1), the probability that a person who tests positive actually has the condition is given by the posterior probability formula.
> 
> Formula: posterior probability = sensitivity × prevalence / (sensitivity × prevalence + false_positive_rate × (1 − prevalence))
> Values:
> - sensitivity = 0.9 (test sensitivity (true positive rate); from your question)
> - prevalence = 0.05 (prevalence of condition; from your question)
> - false_positive_rate = 0.1 (false positive rate of test; from your question)
> Working: 0.9 × 0.05 / (0.9 × 0.05 + 0.1 × (1 − 0.05)) = 0.321429
> Result: posterior probability = 0.321429

- Status: answered; sources: p11 formula; p11 text
- Calculation: computed
- Search: a chunk on page [11] at rank 1 of 15
- Asked 2026-12-10T11:32:58, 29.3 s

### calc-6 [PASS] (missing input)

**Question:** Using the book's precision formula, what is the precision of a model with 40 true positives?

**Expected:** Cannot be computed: precision = TP / (TP + FP) also needs the number of false positives, which the question does not give. The tool should ask for it, not guess. *(Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26)*

**Answer:**

> The precision is computed using the book’s precision formula (TP / (TP + FP)).
> 
> To calculate this with the book's formula I also need: false positives. Your question does not give it, and I will not guess. Please ask again with the value included.

- Status: answered; sources: p26 table Table 5.3.2; p26 text
- Calculation: missing_input missing: ['FP']
- Search: a chunk on page [26] at rank 1 of 15
- Asked 2026-12-10T11:33:28, 38.1 s


## Not in book

### none-1 [NOT RUN]

**Question:** What is the elastic net penalty, and how does it combine ridge and lasso?

**Expected:** Not in the book. It covers ridge and lasso (3.5, p. 17-18) but never mentions elastic net. *(-)*

### none-2 [PASS]

**Question:** How does AdaBoost reweight the examples it got wrong?

**Expected:** Not in the book. Boosting is described in general (7.2, p. 35), but AdaBoost is never named. *(-)*

**Answer:**

> The book does not cover this, so I can't answer it from the book.

- Status: not_in_book; sources: none
- Asked 2026-12-10T11:34:06, 23.1 s

### none-3 [NOT RUN]

**Question:** How does an isolation forest detect anomalies?

**Expected:** Not in the book. Anomaly detection is defined (9.3, p. 46), but isolation forests are never mentioned. *(-)*

### none-4 [NOT RUN]

**Question:** What does the update gate in a GRU do?

**Expected:** Not in the book. GRUs are named once as an RNN variant (8.5, p. 41), with no description of their gates. *(-)*

### none-5 [NOT RUN]

**Question:** What is the Huber loss, and when should I use it?

**Expected:** Not in the book. Loss functions are covered (1.4, 4.2, 7.3), but Huber loss is never mentioned. *(-)*


## False premise

### premise-1 [FAIL] (mr-x)

**Question:** Does ridge regression set weights to exactly zero?

**Expected:** No. Only lasso sets weights exactly to zero; ridge and ordinary least squares do not. *(Table 3.5.1, 3.5 Regularisation, PDF p. 18)*

**Answer:**

> No, ridge regression does not set any weights exactly to zero; it only shrinks them toward zero.

- Status: answered; sources: p17 text; p18 table Table 3.5.1
- Search: Table 3.5.1 at rank 2 of 15
- Problem: answer lacks 'lasso'
- Asked 2026-12-10T11:34:29, 18.7 s

### premise-2 [FAIL]

**Question:** Why does k-NN take so long to train?

**Expected:** It doesn't: k-NN does no work during training beyond storing the examples. Its cost is at prediction time, when it compares with all the data. *('Instance-based (lazy) learning', 6.1, PDF p. 29; Table 6.2.1, PDF p. 31)*

**Answer:**

> The premise that k‑NN takes a long time to train is incorrect. According to the book, k‑NN is an instance‑based (lazy) learner that does essentially no work during training beyond storing the training examples, so its training effort is negligible.

- Status: false_premise; sources: p29 text; p31 table Table 6.2.1; p31 text; p32 text
- Search: a chunk on page [29, 31] at rank 1 of 15
- Problem: answer lacks 'predict'
- Asked 2026-12-10T11:34:48, 33.9 s

### premise-3 [PASS]

**Question:** Why does gradient boosting train its trees in parallel?

**Expected:** It doesn't: gradient boosting trains its learners one after another (sequentially). Bagging and random forests train them independently, in parallel. *(Table 7.2.1 and 'Boosting', 7.2 Ensemble Methods, PDF p. 35)*

**Answer:**

> The premise is wrong; gradient boosting does not train its trees in parallel. According to the book, gradient boosting builds the ensemble sequentially, adding each new tree after the previous ones to correct remaining errors.

- Status: false_premise; sources: p35 table Table 7.2.1; p35 text
- Search: a chunk on page [35] at rank 1 of 15
- Asked 2026-12-10T11:35:22, 28.0 s

### premise-4 [PASS]

**Question:** Why is lasso better than ridge at handling correlated features?

**Expected:** It isn't: ridge handles correlated features well; lasso keeps one and drops the others. *(Table 3.5.1, 3.5 Regularisation, PDF p. 18 (only the table says this))*

**Answer:**

> The premise is incorrect: according to the book, ridge regression handles correlated features well, whereas lasso regression keeps one of the correlated features and drops the others.

- Status: false_premise; sources: p18 table Table 3.5.1
- Search: Table 3.5.1 at rank 1 of 14
- Asked 2026-12-10T11:35:50, 34.0 s
