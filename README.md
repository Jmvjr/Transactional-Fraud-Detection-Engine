# Transactional Fraud Detection Engine

An explainable risk-scoring pipeline that converts raw card transactions into prioritized fraud alerts for Compliance and Financial Crime Operations teams. It combines deterministic controls, supervised classification, and behavioral anomaly detection while preserving point-in-time correctness.

> This portfolio MVP uses synthetic data. It demonstrates analytical and engineering decisions; it is not a production fraud control or a substitute for investigator review.

## Business objective

Fraud teams need a manageable alert queue, evidence supporting each decision, and metrics exposing the trade-off between fraud coverage and false positives. This engine produces:

- velocity signals over one-hour and 24-hour windows;
- deviations from each customer's trailing 30-day amount profile;
- merchant and category familiarity;
- geographic, channel, card-presence, and unusual-hour indicators;
- a hybrid score combining a class-weighted classifier, Isolation Forest, and policy rules;
- reason codes and `LOW`, `MONITOR`, `HIGH`, or `CRITICAL` priorities;
- precision, recall, alert rate, PR-AUC, and precision at the top 5%;
- BI-ready CSV outputs and a standalone HTML monitoring report.

## Architecture

```mermaid
flowchart LR
    A[Transaction source] --> B[Raw zone / S3]
    B --> C[Schema validation]
    C --> D[Point-in-time features]
    D --> E1[Policy rules]
    D --> E2[Logistic classifier]
    D --> E3[Isolation Forest]
    E1 & E2 & E3 --> F[Hybrid risk score]
    F --> G[Prioritized alert queue]
    G --> H[Investigation / disposition]
    F --> I[Athena / BI monitoring]
    H -. feedback .-> E2
```

The local implementation executes this flow as a batch pipeline. The AWS reference maps storage to S3, processing to Glue or container workloads, metadata to Glue Data Catalog, querying to Athena, and notifications to SNS. See [the architecture record](docs/architecture.md) and [the infrastructure template](infrastructure/template.yaml).

## Quick start

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
fraud-engine demo --output-dir artifacts/demo
```

Without installing the package:

```bash
PYTHONPATH=src python -m fraud_engine demo --output-dir artifacts/demo
```

Open `artifacts/demo/fraud_monitoring_report.html`. The directory also contains:

| Artifact | Purpose |
|---|---|
| `transactions.csv` | Reproducible synthetic source data |
| `features.csv` | Auditable point-in-time feature table |
| `hybrid_risk_model.joblib` | Serialized fitted model bundle |
| `scored_transactions.csv` | Complete validation-period decisions |
| `alerts.csv` | Investigator queue ordered by risk |
| `metrics.json` | Model and operational validation metrics |
| `model_drivers.csv` | Largest logistic-model coefficients |
| `fraud_monitoring_report.html` | Portable management dashboard |

## CLI workflows

```bash
fraud-engine generate --output data/raw/transactions.csv
fraud-engine train --input data/raw/transactions.csv --output-dir artifacts/model
fraud-engine score \
  --input data/raw/new_transactions.csv \
  --model artifacts/model/hybrid_risk_model.joblib \
  --output artifacts/scored_transactions.csv
```

Input data must follow [the data dictionary](docs/data_dictionary.md). Training uses a chronological 75/25 split. Customer rolling features use left-closed windows so the current transaction never contributes to its own historical profile.

## Score and alert design

```text
risk_score = 0.70 × supervised_probability
           + 0.15 × normalized_anomaly_score
           + 0.15 × deterministic_rule_score
```

The default alert threshold is `0.65`. In practice it should be selected against investigation capacity, fraud loss, customer friction, and the relative cost of false negatives and false positives. Reason codes keep policy and behavioral evidence visible even when the model is dominant. See [the model card](docs/model_card.md) for assumptions and limitations.

## SQL and BI

The `sql/` directory contains a PostgreSQL schema, a point-in-time feature view, and Compliance monitoring queries. Generated CSVs can be loaded into Power BI, Tableau, or QuickSight. Suggested pages are in [the BI specification](docs/bi_dashboard.md).

## Engineering quality

```bash
make check
make demo
docker build -t fraud-engine .
docker run --rm -v "$PWD/artifacts:/app/artifacts" fraud-engine
```

Tests cover schema enforcement, temporal leakage prevention, rule explainability, and full artifact generation. CI runs linting and tests on each push and pull request.

## Repository layout

```text
src/fraud_engine/   Python package and CLI
sql/                Warehouse schema, features, and monitoring queries
tests/              Unit and integration tests
docs/               Architecture, data contract, model card, and BI design
infrastructure/     AWS reference resources
data/               Local data placeholders
```

## Responsible use

Fraud labels may encode investigation bias, and behavioral profiles can disproportionately affect customers with sparse or changing activity. Production adoption requires legal review, model-risk governance, access controls, drift and fairness monitoring, documented overrides, and a human decision maker for adverse actions. Never use synthetic validation results as evidence of real-world performance.

## License

MIT
