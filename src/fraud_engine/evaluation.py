"""Metrics aligned with fraud detection and alert operations."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_alerts(scored: pd.DataFrame) -> dict[str, float | int]:
    """Evaluate model discrimination and the operational alert threshold."""
    labels = scored["is_fraud"].astype(int)
    predictions = scored["is_alert"].astype(int)
    tn, fp, fn, tp = confusion_matrix(labels, predictions, labels=[0, 1]).ravel()
    top_count = max(1, int(np.ceil(len(scored) * 0.05)))
    top_labels = scored.nlargest(top_count, "risk_score")["is_fraud"]

    return {
        "transactions": int(len(scored)),
        "fraud_cases": int(labels.sum()),
        "alert_count": int(predictions.sum()),
        "alert_rate": float(predictions.mean()),
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "average_precision": float(average_precision_score(labels, scored["risk_score"])),
        "roc_auc": float(roc_auc_score(labels, scored["risk_score"])),
        "precision_at_5_percent": float(top_labels.mean()),
        "true_positives": int(tp),
        "false_positives": int(fp),
        "true_negatives": int(tn),
        "false_negatives": int(fn),
    }
