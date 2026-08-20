"""Orchestration for training, validation, scoring, and artifact creation."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from fraud_engine.config import ModelConfig
from fraud_engine.data import SyntheticDataConfig, generate_transactions, save_transactions
from fraud_engine.evaluation import evaluate_alerts
from fraud_engine.features import build_features
from fraud_engine.modeling import HybridRiskModel
from fraud_engine.reporting import build_html_report
from fraud_engine.validation import validate_transactions

DEFAULT_MODEL_CONFIG = ModelConfig()
DEFAULT_SYNTHETIC_CONFIG = SyntheticDataConfig()


def run_training_pipeline(
    transactions: pd.DataFrame,
    output_dir: str | Path,
    model_config: ModelConfig = DEFAULT_MODEL_CONFIG,
) -> dict[str, float | int]:
    """Train on an earlier time period and evaluate on the latest period."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    validated = validate_transactions(transactions, require_label=True)
    features = build_features(validated)
    split_index = int(len(features) * (1 - model_config.test_fraction))
    if split_index <= 0 or split_index >= len(features):
        raise ValueError("dataset is too small for the configured temporal split")
    training = features.iloc[:split_index].copy()
    validation = features.iloc[split_index:].copy()

    model = HybridRiskModel.fit(training, model_config)
    scored = model.score(validation)
    metrics = evaluate_alerts(scored)
    metrics["training_transactions"] = int(len(training))
    metrics["validation_start"] = validation["event_timestamp"].min().isoformat()
    metrics["validation_end"] = validation["event_timestamp"].max().isoformat()

    joblib.dump(model, destination / "hybrid_risk_model.joblib")
    features.to_csv(destination / "features.csv", index=False)
    scored.to_csv(destination / "scored_transactions.csv", index=False)
    scored.loc[scored["is_alert"]].sort_values("risk_score", ascending=False).to_csv(
        destination / "alerts.csv", index=False
    )
    model.top_supervised_drivers().to_csv(destination / "model_drivers.csv", index=False)
    (destination / "metrics.json").write_text(
        json.dumps(metrics, indent=2, default=str), encoding="utf-8"
    )
    build_html_report(scored, metrics, destination / "fraud_monitoring_report.html")
    return metrics


def run_demo(
    output_dir: str | Path,
    synthetic_config: SyntheticDataConfig = DEFAULT_SYNTHETIC_CONFIG,
) -> dict[str, float | int]:
    """Generate sample data and execute the complete training pipeline."""
    destination = Path(output_dir)
    transactions = generate_transactions(synthetic_config)
    save_transactions(transactions, destination / "transactions.csv")
    return run_training_pipeline(transactions, destination)


def score_file(input_path: str | Path, model_path: str | Path, output_path: str | Path) -> Path:
    """Score an ingestion file with a previously fitted hybrid model."""
    transactions = pd.read_csv(input_path)
    features = build_features(validate_transactions(transactions, require_label=False))
    model: HybridRiskModel = joblib.load(model_path)
    scored = model.score(features)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    scored.to_csv(destination, index=False)
    return destination
