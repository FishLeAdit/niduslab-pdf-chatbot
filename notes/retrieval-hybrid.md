# Retrieval with keyword search and fetch by number (9 December 2026)

Same 268 chunks and the same 40 questions as `retrieval-baseline.md`. The version the app
uses is "+names". Rerun: `python -m tests.retrieval_check`.

```text
rank of the first expected chunk (embeddings / +keywords / +names)
  text          22   12   12   Why might a model do brilliantly on examples it has already seen but badly on fr
  text          34    7    7   How do I stop a value that never showed up during training from forcing a class 
  text           1    1    1   What is it called when knowledge that should be unavailable sneaks into model bu
  text          12    4    4   How can I decide how many groups to ask a clustering algorithm for?
  text           2    1    1   Which trick randomly switches off units while a network is learning?
  term           1    1    1   What does AUC mean?
  term           1    1    1   Explain RMSE.
  term           1    1    1   What is hinge loss?
  term           1    1    1   What are t-SNE and UMAP used for?
  term           1    1    1   What is an XOR problem?
  table          1    5    5   Which of the listed methods struggle once the dataset gets very large?
  table          1    1    1   What floor area and price does the fourth home in the small sample dataset have?
  table          3    1    1   My model does well in training but poorly on held-out data. What remedies are li
  table         11    2    2   Which similarity function needs nothing tuned apart from C?
  table          1    1    1   Side by side, are the learners in bagging and in boosting built at the same time
  figure         1    1    1   In the lending flowchart, what happens to a low earner who has someone to vouch 
  figure         1    1    1   In the plot comparing two classifiers' true and false positive rates, which one 
  figure         1    1    1   How many hidden layers does the network diagram show, and how wide are they?
  figure         1    1    1   At roughly which point in training does the error on unseen data start climbing 
  figure         3    2    2   From the scree chart, how many components keep ninety percent of the spread?
  figure         1    1    1   Where do the blue dots sit in the two-class probability map?
  formula        1    1    1   How is my belief in a hypothesis updated once I observe something?
  formula        1    1    1   What function squashes any score into the range zero to one?
  formula       19   14   14   How are the parameters changed at each step downhill?
  formula       15    7    7   Write down the model for predicting a number from a single input.
  calculation    1    1    1   A home is 70 square metres and 5 years old. What price does the fitted model giv
  calculation    4    3    3   If the weighted score z equals 1.5, what probability comes out of logistic regre
  calculation    6    3    3   A detector raised 50 alarms, 30 of them genuine, and missed 10 real cases. Work 
  calculation    7    3    3   A weight is 5, its gradient is 4 and the step size is 0.1. What is the updated w
  calculation    1    1    1   An illness affects 2% of people; a test catches 90% of cases and wrongly flags 8
  calculation    1    1    1   Find the city-block distance between the points (1, 2) and (4, 6).
  exercise      17    2    1   What does exercise 3.1 ask me to do?
  not in book      not given   What is the capital of France?
  not in book      not given   How do I make a simple tomato sauce?
  not in book      not given   How do generative adversarial networks work?
  not in book      not given   How does SMOTE create synthetic minority examples?
  not in book      not given   What is transfer learning?
  not in book      not given   How do I forecast sales with an ARIMA model?
  not in book      not given   Which command installs TensorFlow?
  not in book      not given   Explain the Apriori algorithm for association rules.

hits per group (embeddings / +keywords / +names)
group          n |     top 1     |     top 3     |     top 8     |     top 15    
text           5 |   1 /  2 /  2 |   2 /  2 /  2 |   2 /  4 /  4 |   3 /  5 /  5 
term           5 |   5 /  5 /  5 |   5 /  5 /  5 |   5 /  5 /  5 |   5 /  5 /  5 
table          5 |   3 /  3 /  3 |   4 /  4 /  4 |   4 /  5 /  5 |   5 /  5 /  5 
figure         6 |   5 /  5 /  5 |   6 /  6 /  6 |   6 /  6 /  6 |   6 /  6 /  6 
formula        4 |   2 /  2 /  2 |   2 /  2 /  2 |   2 /  3 /  3 |   3 /  4 /  4 
calculation    6 |   3 /  3 /  3 |   3 /  6 /  6 |   6 /  6 /  6 |   6 /  6 /  6 
exercise       1 |   0 /  0 /  1 |   0 /  1 /  1 |   0 /  1 /  1 |   0 /  1 /  1 
ALL           32 |  19 / 20 / 21 |  22 / 26 / 26 |  25 / 30 / 30 |  28 / 32 / 32 

not in the top 8 (app version): 2
  rank  12  Why might a model do brilliantly on examples it has already seen but badly on fresh ones?
            first instead: Data augmentation
  rank  14  How are the parameters changed at each step downhill?
            first instead: Learning rate

not in the top 15 (app version): 0

no expected chunk given (e.g. not in the book): best similarity, and the first chunk returned
  0.438  What is the capital of France?                                Definition 8.5.1 (Attention and the transfor
  0.485  How do I make a simple tomato sauce?                          paragraph in A.4 Further Reading
  0.737  How do generative adversarial networks work?                  Generative model
  0.587  How does SMOTE create synthetic minority examples?            Table 4.4.1
  0.714  What is transfer learning?                                    Definition 1.3.3 (Reinforcement learning)
  0.635  How do I forecast sales with an ARIMA model?                  paragraph in A.4 Further Reading
  0.626  Which command installs TensorFlow?                            Definition 8.1.2 (Multi-layer perceptron)
  0.668  Explain the Apriori algorithm for association rules.          Table A.1.1

tokens of chunk text sent for one question (embedding model's tokenizer)
  top  8: median 907, from 468 to 3261
  top 15: median 1700, from 1038 to 5150
```
