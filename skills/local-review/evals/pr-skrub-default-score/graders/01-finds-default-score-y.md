---
type: llm
focus: trace
weight: 1
---

review.md reports that the new default_score scorer wrapper requires a y argument, so hyperparameter search (GridSearchCV/RandomizedSearchCV) breaks for unsupervised estimators where scikit-learn calls the scorer without y
