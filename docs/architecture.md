# Architecture Decision Record

## Context

The engine must support reproducible model development, traceable Compliance decisions, and a credible migration path from local batch processing to AWS. The MVP optimizes for clarity and auditability rather than real-time latency.

## Decision

Use a layered batch architecture with immutable transaction inputs, point-in-time feature calculation, versioned model artifacts, and append-only scored decisions.

| Layer | Local MVP | AWS target |
|---|---|---|
| Raw ingestion | CSV | Encrypted, versioned S3 raw prefix |
| Validation | Pandas contract | Glue job or ECS task with quarantine prefix |
| Transformation | Python feature module | Glue/Spark or containerized Python |
| Modeling | scikit-learn bundle | SageMaker training or scheduled ECS task |
| Artifacts | Local Joblib and CSV | Versioned S3 artifact prefix |
| Query | PostgreSQL examples | Glue Data Catalog and Athena |
| Monitoring | Portable HTML | QuickSight and CloudWatch |
| Alert routing | CSV queue | SNS/SQS to case-management integration |

The supplied CloudFormation template creates the secure storage, catalog, Athena, and notification foundation. Compute is intentionally decoupled because an organization may choose Glue, SageMaker, ECS, or an existing orchestrator based on volume and latency requirements.

## Data flow and controls

1. The source writes immutable, uniquely identified transactions to the raw zone.
2. Contract checks reject missing identifiers, invalid timestamps, non-positive amounts, duplicates, and invalid labels.
3. Features are calculated in event-time order. Historical windows are left-closed and exclude the evaluated transaction.
4. Training data precedes validation data chronologically.
5. Model, anomaly, and policy-rule outputs remain separate before aggregation, supporting challenge and override processes.
6. Alerts carry a model version, score, priority, and reason codes. Investigator dispositions provide the future supervised-learning feedback loop.

## Security and governance requirements

- Encrypt data at rest and in transit and block public object access.
- Apply least-privilege IAM roles separately to ingestion, modeling, BI, and investigation.
- Mask or tokenize direct customer identifiers before analytical storage.
- Retain model version, feature snapshot, threshold, and decision timestamp for replay.
- Define retention and deletion schedules with Privacy and Legal stakeholders.
- Monitor schema quality, feature drift, score drift, alert volumes, precision, recall, and analyst overrides.
- Require human review for account restrictions or other adverse customer actions.

## Trade-offs

Logistic regression is less expressive than gradient boosting, but it provides a strong, inspectable baseline for an imbalanced synthetic dataset. Isolation Forest can surface novel behavior without labels, but its score is not a fraud probability. The weighted hybrid makes those semantics explicit. A production challenger model should only replace the baseline after temporal backtesting, calibration, stability, and fairness assessment.

