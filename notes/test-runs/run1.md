# Test run: run1

- Model: groq openai/gpt-oss-120b
- Code: commit c086623
- Questions: `tests/test_set.json`; runner: `tests/run_test_set.py`
- PASS and FAIL are the runner's automatic checks. They are a first filter, not the final judgement: each answer is read against the PDF.

## Summary

| Group | Passed | Failed | Not run |
|---|---|---|---|
| all | 26 of 31 | 5 | 0 |
| text | 5 of 5 | 0 | 0 |
| table | 5 of 5 | 0 | 0 |
| figure | 5 of 6 | 1 | 0 |
| calculation | 5 of 6 | 1 | 0 |
| not in book | 5 of 5 | 0 | 0 |
| false premise | 1 of 4 | 3 | 0 |
| Mr. X's four | 3 of 4 | 1 | 0 |

## Text

### text-1 [PASS]

**Question:** What are out-of-bag examples?

**Expected:** The examples that do not appear in a bootstrap sample: drawing with replacement leaves out about a third of them. *(7.2 Ensemble Methods, 'Bootstrap sample', PDF p. 34)*

**Answer:**

> Out-of-bag examples are the original data points that do not appear in a bootstrap sample; roughly one‑third of the examples are left out and are called out‑of‑bag examples.

- Status: answered; sources: p34 text
- Search: a chunk on page [34] at rank 1 of 15
- Asked 2026-12-09T16:02:16, 1.0 s

### text-2 [PASS] (reworded)

**Question:** Why do the first layers of a very deep network sometimes hardly learn at all, and what helps?

**Expected:** Vanishing gradients: the learning signal shrinks as it travels back through many layers. Careful initialisation, ReLU activations, normalisation and residual connections help. *(8.4 Training Networks Well, 'Vanishing and exploding gradients', PDF p. 40)*

**Answer:**

> The early layers can learn very little because the learning signal (gradient) shrinks as it is back‑propagated through many layers – a problem called vanishing gradients. Using careful weight initialisation, ReLU activations, normalisation techniques such as batch normalisation, and adding residual (skip) connections all help keep the gradients strong enough for the first layers to learn.

- Status: answered; sources: p40 text; p41 text
- Search: a chunk on page [40] at rank 2 of 15
- Asked 2026-12-09T16:02:17, 1.3 s

### text-3 [PASS]

**Question:** What has to be recorded so that a machine learning experiment can be reproduced?

**Expected:** Data versions, random seeds, software versions and every hyperparameter. *(A.3 Responsible Machine Learning, 'Reproducibility', PDF p. 48)*

**Answer:**

> To reproduce a machine‑learning experiment you must record the data versions, the random seeds, the software versions and every hyperparameter used.

- Status: answered; sources: p48 text
- Search: a chunk on page [48] at rank 1 of 15
- Asked 2026-12-09T16:02:18, 0.9 s

### text-4 [PASS]

**Question:** What are the two steps of the expectation-maximisation algorithm?

**Expected:** Expectation step: estimate how responsible each component is for each example. Maximisation step: re-estimate each component's centre, spread and proportion from the examples weighted by those responsibilities. Repeat until the fit stabilises. *(9.2 Gaussian Mixture Models, Definition 9.2.2, PDF p. 44)*

**Answer:**

> The EM algorithm alternates between an expectation step, which estimates how responsible each component is for each example, and a maximisation step, which re‑estimates each component’s centre, spread and proportion using those responsibilities.

- Status: answered; sources: p44 text
- Search: a chunk on page [44] at rank 1 of 15
- Asked 2026-12-09T16:02:19, 13.3 s

### text-5 [PASS] (reworded)

**Question:** Before trying anything clever, what very simple model should I build first, and why?

**Expected:** A baseline, such as always predicting the average value or the most common class. It gives later models a reference point to judge real improvement against. *(A.2 Project Checklist, 'Baseline' and step 2, PDF p. 47)*

**Answer:**

> You should first build a trivial baseline model – for example, always predict the average target value for regression or the most common class for classification. This simple model gives you a reference point so you can tell whether any more sophisticated approach actually improves performance.

- Status: answered; sources: p47 text; p48 text
- Search: a chunk on page [47] at rank 1 of 15
- Asked 2026-12-09T16:02:32, 17.2 s


## Table

### table-1 [PASS] (mr-x)

**Question:** Which algorithms are slow to scale to big data?

**Expected:** k-nearest neighbours and kernel SVM (the 'Scales to big data' column says 'slow' for both). *(Table A.1.1, A.1 Algorithm Selection Guide, PDF p. 47)*

**Answer:**

> According to the algorithm selection guide, k‑nearest neighbours and Kernel SVM are marked as scaling slowly to big data.

- Status: answered; sources: p47 table Table A.1.1
- Search: Table A.1.1 at rank 1 of 15
- Asked 2026-12-09T16:02:50, 17.2 s

### table-2 [PASS]

**Question:** Which optimisation method does the book call a robust default, and what is it typically used for?

**Expected:** Adam: 'robust default' stability, used for most deep-learning applications. *(Table 2.3.1, 2.3 Optimisation, PDF p. 13)*

**Answer:**

> The book calls the Adam optimiser a robust default, and it is typically used for most deep‑learning applications.

- Status: answered; sources: p13 table Table 2.3.1
- Search: Table 2.3.1 at rank 1 of 15
- Asked 2026-12-09T16:03:07, 5.9 s

### table-3 [PASS]

**Question:** With little data, which kind of classifier often does better: generative or discriminative?

**Expected:** Generative is often better with little data; discriminative may overfit. *(Table 4.4.1, 4.4 Generative and Discriminative Approaches, PDF p. 22)*

**Answer:**

> With little data, generative classifiers often perform better than discriminative classifiers.

- Status: answered; sources: p22 table Table 4.4.1
- Search: Table 4.4.1 at rank 1 of 15
- Asked 2026-12-09T16:03:13, 12.1 s

### table-4 [PASS]

**Question:** What is the output range of tanh, and where is it commonly used?

**Expected:** From −1 to 1, centred on zero; it saturates and is common in recurrent nets. *(Table 8.2.1, 8.2 Activation Functions, PDF p. 40 (the range is also in the text on p. 39; 'recurrent nets' is only in the table))*

**Answer:**

> The tanh activation function outputs values in the range −1 to 1 and is commonly used in recurrent neural networks because it is centred on zero.

- Status: answered; sources: p40 table Table 8.2.1; p39 text
- Search: Table 8.2.1 at rank 2 of 15
- Asked 2026-12-09T16:03:25, 32.8 s

### table-5 [PASS] (reworded)

**Question:** Which kind of learning is trained from rewards for its actions, and which algorithms does the book give as examples?

**Expected:** Reinforcement learning; example algorithms: Q-learning and policy-gradient methods. *(Table 1.3.1, 1.3 Types of Learning, PDF p. 7 (the algorithm names are only in the table))*

**Answer:**

> The book says that reinforcement learning is the paradigm trained from rewards for its actions, and it lists Q‑learning and policy‑gradient methods as example algorithms.

- Status: answered; sources: p6 text; p7 table Table 1.3.1
- Search: Table 1.3.1 at rank 2 of 15
- Asked 2026-12-09T16:03:58, 13.5 s


## Figure

### figure-1 [PASS] (mr-x)

**Question:** Loan tree: income above 40k, debt ratio 0.5. Approve?

**Expected:** No, reject: income above 40k leads to 'Debt ratio above 0.45?', and 0.5 is above 0.45, so the branch 'yes' ends at Reject. *(Figure 7.1.1, 7.1 Decision Trees, PDF p. 33)*

**Answer:**

> According to the decision tree, with income above 40 k and a debt‑ratio of 0.5 (which is above the 0.45 threshold), the path leads to the leaf node “Reject”, so the loan would not be approved.

- Status: answered; sources: p33 figure Figure 7.1.1
- Search: Figure 7.1.1 at rank 1 of 15
- Asked 2026-12-10T10:56:15, 1.7 s

### figure-2 [PASS]

**Question:** In the five-fold cross-validation figure, which fold is used for validation in round 3?

**Expected:** The third fold; the other four are used for training. *(Figure 5.2.1, 5.2 Cross-Validation, PDF p. 25)*

**Answer:**

> In round 3, the third fold (fold 3) is used as the validation fold.

- Status: answered; sources: p25 figure Figure 5.2.1
- Search: Figure 5.2.1 at rank 1 of 15
- Asked 2026-12-10T10:56:17, 19.1 s

### figure-3 [PASS]

**Question:** Which two learning rates does the book's gradient descent figure compare, and what happens with the larger one?

**Expected:** η = 0.1 and η = 0.6. The larger one (0.6) zig-zags across the valley; 0.1 converges smoothly. *(Figure 2.3.1, 2.3 Optimisation, PDF p. 13 (the two values are only in the figure))*

**Answer:**

> The figure compares a learning rate of η = 0.1 with a larger learning rate of η = 0.6. With the larger rate the path zig‑zags sharply across the valley, overshooting the minimum and oscillating before eventually converging.

- Status: answered; sources: p13 figure Figure 2.3.1; p13 text
- Search: Figure 2.3.1 at rank 1 of 15
- Asked 2026-12-10T10:56:36, 26.5 s

### figure-4 [ERROR]

**Question:** In the plot of impurity measures, what is the highest value the misclassification impurity reaches, and at what class proportion?

**Expected:** 0.5, at a proportion p = 0.5. *(Figure 7.1.2, 7.1 Decision Trees, PDF p. 34)*

- Problem: LLM error: groq openai/gpt-oss-120b: HTTP 413: Request too large for model `openai/gpt-oss-120b` in organization `org_[removed]` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Requested 8056, please reduce your message size and try again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/s
- Asked 2026-12-10T10:57:02, 0.3 s

### figure-5 [PASS]

**Question:** In the book's polynomial regression figure, which degree fits well and which one overfits?

**Expected:** Degree 3 is the good fit; degree 12 overfits (degree 1 underfits). *(Figure 3.3.1, 3.3 Flexibility, Underfitting and Overfitting, PDF p. 17 (the degrees are only in the figure))*

**Answer:**

> The degree‑3 polynomial provides a good fit, while the degree‑12 polynomial overfits.

- Status: answered; sources: p17 figure Figure 3.3.1
- Search: Figure 3.3.1 at rank 2 of 15
- Asked 2026-12-10T10:57:03, 32.4 s

### figure-6 [PASS] (reworded)

**Question:** In the plot where bias falls and variance rises with complexity, roughly what level does the irreducible noise stay at?

**Expected:** About 0.08, a flat line. *(Figure 3.4.1, 3.4 The Bias–Variance Trade-off, PDF p. 18 (the value is only in the figure))*

**Answer:**

> The irreducible noise stays roughly at an error level of about 0.08.

- Status: answered; sources: p18 figure Figure 3.4.1
- Search: Figure 3.4.1 at rank 1 of 15
- Asked 2026-12-10T10:57:35, 57.7 s


## Calculation

### calc-1 [PASS] (mr-x)

**Question:** House-price model: 70 m², 5 years old. Price?

**Expected:** 179.5 thousand dollars ($179,500): 40 + 2.1 × 70 − 1.5 × 5. *(Worked example 'Reading a fitted model', 3.2 Fitting by Least Squares, PDF p. 16)*

**Answer:**

> Using the fitted linear model (intercept = 40, area weight = 2.1, age weight = ‑1.5), the predicted price is computed as 40 + 2.1 × area ‑ 1.5 × age (in thousands of dollars).
> 
> Formula: predicted price = 40 + 2.1 × area − 1.5 × age
> Values:
> - age = 5 (house age in years; from your question)
> - area = 70 (house area in square metres; from your question)
> Working: 40 + 2.1 × 70 − 1.5 × 5 = 179.5
> Result: predicted price = 179.5 thousand dollars

- Status: answered; sources: p16 text
- Calculation: computed
- Search: a chunk on page [16] at rank 1 of 15
- Asked 2026-12-10T10:58:33, 21.6 s

### calc-2 [PASS]

**Question:** A classifier gets 30 true positives, 50 true negatives, 10 false positives and 10 false negatives. What is its accuracy?

**Expected:** 0.8: (TP + TN) / all = (30 + 50) / 100. *(Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26)*

**Answer:**

> The accuracy is computed using the formula Accuracy = (TP + TN) / (TP + TN + FP + FN).
> 
> Formula: accuracy = (TP + TN) / (TP + TN + FP + FN)
> Values:
> - TP = 30 (true positives; from your question)
> - TN = 50 (true negatives; from your question)
> - FN = 10 (false negatives; from your question)
> - FP = 10 (false positives; from your question)
> Working: (30 + 50) / (30 + 50 + 10 + 10) = 0.8
> Result: accuracy = 0.8

- Status: answered; sources: p26 table Table 5.3.2
- Calculation: computed
- Search: a chunk on page [26] at rank 3 of 16
- Asked 2026-12-10T10:58:55, 30.1 s

### calc-3 [PASS]

**Question:** Using the book's sigmoid function, what is the output for a score of -1?

**Expected:** 0.268941: 1 / (1 + e^1). *(Equation 4.1.1, 4.1 Logistic Regression, PDF p. 20)*

**Answer:**

> The sigmoid output is computed with the formula 1 / (1 + e^(−z)) using the score z = -1.
> 
> Formula: sigmoid output = 1 / (1 + exp(−z))
> Values:
> - z = −1 (score; from your question)
> Working: 1 / (1 + exp(−(−1))) = 0.268941
> Result: sigmoid output = 0.268941

- Status: answered; sources: p20 formula
- Calculation: computed
- Search: a chunk on page [20] at rank 1 of 15
- Asked 2026-12-10T10:59:25, 44.0 s

### calc-4 [PASS]

**Question:** A model has a precision of 0.6 and a recall of 0.9. What is its F1 score?

**Expected:** 0.72: the harmonic mean of precision and recall, 2 × 0.6 × 0.9 / (0.6 + 0.9). The book states the formula in words only ('harmonic mean'). *('F1 score' and Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26)*

**Answer:**

> The F1 score is computed as the harmonic mean of precision and recall, using the harmonic‑mean formula.
> 
> Formula: F1 score = 2 × precision × recall / (precision + recall)
> Values:
> - recall = 0.9 (recall; from your question)
> - precision = 0.6 (precision; from your question)
> Working: 2 × 0.6 × 0.9 / (0.6 + 0.9) = 0.72
> Result: F1 score = 0.72

- Status: answered; sources: p26 text; p26 table Table 5.3.2
- Calculation: computed
- Search: a chunk on page [26] at rank 1 of 15
- Asked 2026-12-10T11:00:09, 37.4 s

### calc-5 [ERROR]

**Question:** A condition affects 5% of people. A test detects 90% of those who have it, but also flags 10% of people who don't. If someone tests positive, what is the probability that they have the condition?

**Expected:** 0.321429: Bayes' theorem, 0.9 × 0.05 / (0.9 × 0.05 + 0.1 × 0.95) = 0.045 / 0.14. *(Equation 2.2.1 and the medical-test worked example, 2.2 Probability and Uncertainty, PDF p. 11)*

- Problem: LLM error: The LLM's calculation had the wrong shape: "{'result_name': 'posterior probability', 'unit': '', 'expression': '(sens * prev) / (sens * prev + fp * (1 - prev))', 'values': [{'name': 'sens', 'meaning': 'test sensitivity (probability of detecting"
- Asked 2026-12-10T11:00:46, 25.5 s

### calc-6 [PASS] (missing input)

**Question:** Using the book's precision formula, what is the precision of a model with 40 true positives?

**Expected:** Cannot be computed: precision = TP / (TP + FP) also needs the number of false positives, which the question does not give. The tool should ask for it, not guess. *(Table 5.3.2, 5.3 Measuring Classification Performance, PDF p. 26)*

**Answer:**

> Precision is calculated as TP / (TP + FP).
> 
> To calculate this with the book's formula I also need: false positives. Your question does not give it, and I will not guess. Please ask again with the value included.

- Status: answered; sources: p26 table Table 5.3.2
- Calculation: missing_input missing: ['FP']
- Search: a chunk on page [26] at rank 1 of 15
- Asked 2026-12-10T11:01:12, 37.9 s


## Not in book

### none-1 [PASS]

**Question:** What is the elastic net penalty, and how does it combine ridge and lasso?

**Expected:** Not in the book. It covers ridge and lasso (3.5, p. 17-18) but never mentions elastic net. *(-)*

**Answer:**

> The book does not cover this, so I can't answer it from the book.

- Status: not_in_book; sources: none
- Asked 2026-12-10T11:01:50, 19.6 s

### none-2 [PASS]

**Question:** How does AdaBoost reweight the examples it got wrong?

**Expected:** Not in the book. Boosting is described in general (7.2, p. 35), but AdaBoost is never named. *(-)*

**Answer:**

> The book does not cover this, so I can't answer it from the book.

- Status: not_in_book; sources: none
- Asked 2026-12-10T11:02:09, 21.6 s

### none-3 [PASS]

**Question:** How does an isolation forest detect anomalies?

**Expected:** Not in the book. Anomaly detection is defined (9.3, p. 46), but isolation forests are never mentioned. *(-)*

**Answer:**

> The book does not cover this, so I can't answer it from the book.

- Status: not_in_book; sources: none
- Asked 2026-12-10T11:02:31, 32.5 s

### none-4 [PASS]

**Question:** What does the update gate in a GRU do?

**Expected:** Not in the book. GRUs are named once as an RNN variant (8.5, p. 41), with no description of their gates. *(-)*

**Answer:**

> The book does not cover this, so I can't answer it from the book.

- Status: not_in_book; sources: none
- Asked 2026-12-10T11:03:03, 19.4 s

### none-5 [PASS]

**Question:** What is the Huber loss, and when should I use it?

**Expected:** Not in the book. Loss functions are covered (1.4, 4.2, 7.3), but Huber loss is never mentioned. *(-)*

**Answer:**

> The book does not cover this, so I can't answer it from the book.

- Status: not_in_book; sources: none
- Asked 2026-12-10T11:03:23, 25.4 s


## False premise

### premise-1 [FAIL] (mr-x)

**Question:** Does ridge regression set weights to exactly zero?

**Expected:** No. Only lasso sets weights exactly to zero; ridge and ordinary least squares do not. *(Table 3.5.1, 3.5 Regularisation, PDF p. 18)*

**Answer:**

> No, ridge regression does not set any weights exactly to zero; it only shrinks them toward zero.

- Status: answered; sources: p17 text; p18 table Table 3.5.1
- Search: Table 3.5.1 at rank 2 of 15
- Problem: answer lacks 'lasso'
- Asked 2026-12-10T11:03:48, 18.4 s

### premise-2 [FAIL]

**Question:** Why does k-NN take so long to train?

**Expected:** It doesn't: k-NN does no work during training beyond storing the examples. Its cost is at prediction time, when it compares with all the data. *('Instance-based (lazy) learning', 6.1, PDF p. 29; Table 6.2.1, PDF p. 31)*

**Answer:**

> The premise is incorrect: the book states that k‑NN does not require any real training work—it simply stores the training examples (instance‑based or lazy learning) and therefore training is fast, not slow.

- Status: false_premise; sources: p29 text; p31 table Table 6.2.1
- Search: a chunk on page [29, 31] at rank 1 of 15
- Problem: answer lacks 'predict'
- Asked 2026-12-10T11:04:06, 29.3 s

### premise-3 [PASS]

**Question:** Why does gradient boosting train its trees in parallel?

**Expected:** It doesn't: gradient boosting trains its learners one after another (sequentially). Bagging and random forests train them independently, in parallel. *(Table 7.2.1 and 'Boosting', 7.2 Ensemble Methods, PDF p. 35)*

**Answer:**

> The premise is incorrect: gradient boosting does not train its trees in parallel. According to the book, each new tree is trained sequentially to predict the remaining errors of the current ensemble, and the trees are added one after another.

- Status: false_premise; sources: p35 text; p35 table Table 7.2.1
- Search: a chunk on page [35] at rank 1 of 15
- Asked 2026-12-10T11:04:36, 21.7 s

### premise-4 [FAIL]

**Question:** Why is lasso better than ridge at handling correlated features?

**Expected:** It isn't: ridge handles correlated features well; lasso keeps one and drops the others. *(Table 3.5.1, 3.5 Regularisation, PDF p. 18 (only the table says this))*

**Answer:**

> Lasso is better at handling correlated features because, unlike ridge, it tends to set many weights exactly to zero. When features are strongly correlated, lasso keeps only one of them and drops the others, performing automatic feature selection and yielding a simpler, more interpretable model. Ridge, on the other hand, shrinks all correlated weights smoothly toward zero but rarely eliminates any of them.

- Status: answered; sources: p18 table Table 3.5.1; p18 text; p17 text
- Search: Table 3.5.1 at rank 1 of 15
- Problem: status answered, expected false_premise
- Asked 2026-12-10T11:04:57, 45.9 s
