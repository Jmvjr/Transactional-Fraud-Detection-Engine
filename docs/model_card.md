# Model Card

## Intended use

Prioritize transaction reviews and demonstrate a governed analytical workflow for fraud and Compliance operations. The score should assist trained investigators, not independently determine customer guilt, block accounts, or satisfy regulatory obligations.

## Model components

- Class-weighted logistic regression handles label imbalance and produces an inspectable baseline probability.
- Isolation Forest identifies unusual behavioral combinations without using the fraud label.
- Deterministic controls preserve explicit policy signals and readable reason codes.

The default combination is 70%, 15%, and 15%, respectively. Numeric values are imputed and standardized; categorical values are one-hot encoded with safe handling for unseen categories.

## Validation design

The final 25% of transactions by event time forms the holdout set. Reported metrics include precision and recall at the operating threshold, PR-AUC for imbalanced classification, ROC-AUC, alert rate, confusion-matrix counts, and precision among the top 5% of scores.

Before production, validation must also cover multiple out-of-time periods, probability calibration, expected loss, segment stability, feature drift, data quality, fairness proxies, stress scenarios, and investigator capacity. Threshold selection should be documented and approved.

## Limitations

- Synthetic patterns are deliberately learnable and do not represent production performance.
- Batch scoring cannot support authorization-time decisions.
- New-customer history is sparse; early familiarity and deviation features carry limited information.
- Isolation scores depend on the training population and require drift monitoring.
- The sample does not model linked accounts, devices, graph patterns, chargeback delay, or currency conversion.
- Global logistic coefficients explain model behavior, while transaction reason codes describe material signals; neither is a causal explanation.

## Monitoring

Track input completeness, duplicate rates, feature/score distributions, alert volumes by segment, precision after label maturity, recall estimates, handling time, overrides, and confirmed loss. Define warning and breach thresholds, ownership, escalation, rollback, and retraining criteria before deployment.

