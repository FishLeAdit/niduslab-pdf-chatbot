# Retrieval baseline: embeddings only (9 December 2026)

Setup: 268 chunks, 274 vectors, `BAAI/bge-small-en-v1.5`, ChromaDB, cosine similarity,
query prefix on questions only. Questions: `tests/retrieval_questions.json` (written by
Claude Code; not the Stage 7 test set). Rerun: `python -m tests.retrieval_check` at this commit.

Right chunk in the top 15 (with prefix): 28 of 32.

## Misses (not in the top 8, with prefix)

| Question | Group | Expected | Actual rank | Ranked first instead |
|---|---|---|---|---|
| Why might a model do brilliantly on examples it has already seen but badly on fresh ones? | text | Definition 3.3.1 | 22 | paragraph in 5 Model Evaluation and Selectio |
| How do I stop a value that never showed up during training from forcing a class probability to zero? | text | Definition 6.2.2 | 34 | Calibration |
| How can I decide how many groups to ask a clustering algorithm for? | text | Elbow method | 12 | Hierarchical clustering |
| Which similarity function needs nothing tuned apart from C? | table | Table 7.3.1 | 11 | Approximate nearest-neighbour search |
| How are the parameters changed at each step downhill? | formula | Equation 2.3.1 | 19 | Figure 2.3.1 |
| Write down the model for predicting a number from a single input. | formula | Equation 3.1.1 | 15 | Model |
| What does exercise 3.1 ask me to do? | exercise | exercises / Chapter 3 Exercises | 17 | Definition 1.3.3 (Reinforcement learning) |

## Full output

`rank` is in the top 8; `-` means not there. "plain" is without the prefix.

```text
group              rank     top score   question / top result with prefix
             plain pref   plain  pref
text             -    -   0.715 0.677   Why might a model do brilliantly on examples it has already seen but b
                                           top was: paragraph in 5 Model Evaluation and Selectio
text             -    -   0.659 0.657   How do I stop a value that never showed up during training from forcin
                                           top was: Calibration
text             4    1   0.709 0.674   What is it called when knowledge that should be unavailable sneaks int
text             -    -   0.739 0.717   How can I decide how many groups to ask a clustering algorithm for?
                                           top was: Hierarchical clustering
text             3    2   0.707 0.686   Which trick randomly switches off units while a network is learning?
                                           top was: Vanishing and exploding gradients
term             1    1   0.714 0.683   What does AUC mean?
term             1    1   0.766 0.749   Explain RMSE.
term             1    1   0.833 0.833   What is hinge loss?
term             1    1   0.652 0.639   What are t-SNE and UMAP used for?
term             1    1   0.771 0.787   What is an XOR problem?
table            1    1   0.718 0.678   Which of the listed methods struggle once the dataset gets very large?
table            1    1   0.754 0.676   What floor area and price does the fourth home in the small sample dat
table            3    3   0.724 0.705   My model does well in training but poorly on held-out data. What remed
                                           top was: Chapter Summary
table            -    -   0.674 0.631   Which similarity function needs nothing tuned apart from C?
                                           top was: Approximate nearest-neighbour search
table            1    1   0.781 0.740   Side by side, are the learners in bagging and in boosting built at the
figure           2    1   0.660 0.631   In the lending flowchart, what happens to a low earner who has someone
figure           1    1   0.793 0.773   In the plot comparing two classifiers' true and false positive rates, 
figure           1    1   0.788 0.769   How many hidden layers does the network diagram show, and how wide are
figure           1    1   0.743 0.714   At roughly which point in training does the error on unseen data start
figure           3    3   0.692 0.676   From the scree chart, how many components keep ninety percent of the s
                                           top was: Explained variance
figure           1    1   0.746 0.701   Where do the blue dots sit in the two-class probability map?
formula          1    1   0.706 0.696   How is my belief in a hypothesis updated once I observe something?
formula          1    1   0.675 0.660   What function squashes any score into the range zero to one?
formula          -    -   0.701 0.688   How are the parameters changed at each step downhill?
                                           top was: Figure 2.3.1
formula          -    -   0.683 0.691   Write down the model for predicting a number from a single input.
                                           top was: Model
calculation      1    1   0.778 0.780   A home is 70 square metres and 5 years old. What price does the fitted
calculation      3    4   0.788 0.778   If the weighted score z equals 1.5, what probability comes out of logi
                                           top was: Odds and log-odds
calculation      8    6   0.669 0.738   A detector raised 50 alarms, 30 of them genuine, and missed 10 real ca
                                           top was: Worked Example: Why accuracy can mislead
calculation      8    7   0.667 0.650   A weight is 5, its gradient is 4 and the step size is 0.1. What is the
                                           top was: Figure 2.3.1
calculation      1    1   0.844 0.848   An illness affects 2% of people; a test catches 90% of cases and wrong
calculation      1    1   0.639 0.629   Find the city-block distance between the points (1, 2) and (4, 6).
exercise         -    -   0.599 0.580   What does exercise 3.1 ask me to do?
                                           top was: Definition 1.3.3 (Reinforcement learning)
not in book    n/a  n/a   0.437 0.438   What is the capital of France?
                                           closest: Layer
not in book    n/a  n/a   0.476 0.485   How do I make a simple tomato sauce?
                                           closest: One-hot encoding
not in book    n/a  n/a   0.743 0.737   How do generative adversarial networks work?
                                           closest: Chapter Summary
not in book    n/a  n/a   0.626 0.587   How does SMOTE create synthetic minority examples?
                                           closest: How to read this book
not in book    n/a  n/a   0.704 0.714   What is transfer learning?
                                           closest: Definition 1.3.3 (Reinforcement learning)
not in book    n/a  n/a   0.662 0.635   How do I forecast sales with an ARIMA model?
                                           closest: How to read this book
not in book    n/a  n/a   0.633 0.626   Which command installs TensorFlow?
                                           closest: Figure 1.5.1
not in book    n/a  n/a   0.721 0.668   Explain the Apriori algorithm for association rules.
                                           closest: paragraph in Preface

group          n |       top 1 |       top 3 |       top 8   (plain / prefix)
text           5 |    0 / 1    |    1 / 2    |    2 / 2   
term           5 |    5 / 5    |    5 / 5    |    5 / 5   
table          5 |    3 / 3    |    4 / 4    |    4 / 4   
figure         6 |    4 / 5    |    6 / 6    |    6 / 6   
formula        4 |    2 / 2    |    2 / 2    |    2 / 2   
calculation    6 |    3 / 3    |    4 / 3    |    6 / 6   
exercise       1 |    0 / 0    |    0 / 0    |    0 / 0   
ALL           32 |   17 / 19   |   22 / 22   |   25 / 25  

Top-result similarity: answerable vs not in the book
  plain   answerable 0.599 to 0.844 | not in book 0.437 to 0.743 | 20 of 32 answerable score no higher than the best outsider
  prefix  answerable 0.580 to 0.848 | not in book 0.438 to 0.737 | 22 of 32 answerable score no higher than the best outsider
```
