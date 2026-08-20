import json

import pandas as pd

from fraud_engine.data import SyntheticDataConfig
from fraud_engine.pipeline import run_demo


def test_demo_pipeline_creates_governance_and_alert_artifacts(tmp_path) -> None:
    metrics = run_demo(
        tmp_path,
        SyntheticDataConfig(
            transactions=800, customers=60, fraud_rate=0.05, random_state=7, days=60
        ),
    )

    expected = {
        "transactions.csv",
        "features.csv",
        "hybrid_risk_model.joblib",
        "scored_transactions.csv",
        "alerts.csv",
        "metrics.json",
        "model_drivers.csv",
        "fraud_monitoring_report.html",
    }
    assert expected.issubset({path.name for path in tmp_path.iterdir()})
    assert 0 <= metrics["precision"] <= 1
    assert 0 <= metrics["recall"] <= 1
    assert metrics["alert_count"] == len(pd.read_csv(tmp_path / "alerts.csv"))
    persisted = json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8"))
    assert persisted["transactions"] == 200
