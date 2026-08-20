"""Hybrid supervised and unsupervised transactional risk model."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from fraud_engine.config import ModelConfig
from fraud_engine.features import MODEL_FEATURES
from fraud_engine.rules import apply_rules

CATEGORICAL_FEATURES = ["merchant_category", "channel", "country"]
NUMERIC_FEATURES = [feature for feature in MODEL_FEATURES if feature not in CATEGORICAL_FEATURES]
ANOMALY_FEATURES = [
    "amount_log",
    "hour",
    "is_foreign",
    "velocity_count_1h",
    "velocity_amount_24h",
    "amount_zscore_30d",
    "category_familiarity",
    "merchant_familiarity",
]
DEFAULT_MODEL_CONFIG = ModelConfig()


def _supervised_pipeline(config: ModelConfig) -> Pipeline:
    numeric = Pipeline(
        [("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
    )
    categorical = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    processor = ColumnTransformer(
        [("numeric", numeric, NUMERIC_FEATURES), ("categorical", categorical, CATEGORICAL_FEATURES)]
    )
    return Pipeline(
        [
            ("processor", processor),
            (
                "classifier",
                LogisticRegression(
                    class_weight="balanced",
                    max_iter=1_000,
                    random_state=config.random_state,
                ),
            ),
        ]
    )


@dataclass
class HybridRiskModel:
    """Combine fraud probability, anomaly score, and deterministic controls."""

    config: ModelConfig
    supervised: Pipeline
    anomaly_preprocessor: Pipeline
    anomaly_model: IsolationForest
    anomaly_low: float
    anomaly_high: float

    @classmethod
    def fit(
        cls, frame: pd.DataFrame, config: ModelConfig = DEFAULT_MODEL_CONFIG
    ) -> HybridRiskModel:
        """Fit both model components on a labeled training partition."""
        labels = frame["is_fraud"].astype(int)
        if labels.nunique() != 2:
            raise ValueError("training data must contain both fraud and legitimate examples")

        supervised = _supervised_pipeline(config)
        supervised.fit(frame[MODEL_FEATURES], labels)

        anomaly_preprocessor = Pipeline(
            [("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
        )
        anomaly_matrix = anomaly_preprocessor.fit_transform(frame[ANOMALY_FEATURES])
        anomaly_model = IsolationForest(
            contamination=config.anomaly_contamination,
            n_estimators=200,
            random_state=config.random_state,
            n_jobs=-1,
        )
        anomaly_model.fit(anomaly_matrix)
        raw_scores = -anomaly_model.decision_function(anomaly_matrix)
        low, high = np.quantile(raw_scores, [0.05, 0.95])
        return cls(
            config=config,
            supervised=supervised,
            anomaly_preprocessor=anomaly_preprocessor,
            anomaly_model=anomaly_model,
            anomaly_low=float(low),
            anomaly_high=float(high),
        )

    def score(self, frame: pd.DataFrame) -> pd.DataFrame:
        """Return component scores, final risk, priority, and reason codes."""
        scored = apply_rules(frame)
        scored["supervised_score"] = self.supervised.predict_proba(scored[MODEL_FEATURES])[:, 1]
        anomaly_matrix = self.anomaly_preprocessor.transform(scored[ANOMALY_FEATURES])
        raw_anomaly = -self.anomaly_model.decision_function(anomaly_matrix)
        scale = max(self.anomaly_high - self.anomaly_low, 1e-9)
        scored["anomaly_score"] = np.clip((raw_anomaly - self.anomaly_low) / scale, 0, 1)
        scored["risk_score"] = np.clip(
            self.config.supervised_weight * scored["supervised_score"]
            + self.config.anomaly_weight * scored["anomaly_score"]
            + self.config.rule_weight * scored["rule_score"],
            0,
            1,
        )
        scored["is_alert"] = scored["risk_score"] >= self.config.alert_threshold
        scored["priority"] = pd.cut(
            scored["risk_score"],
            bins=[-np.inf, 0.40, self.config.alert_threshold, 0.85, np.inf],
            labels=["LOW", "MONITOR", "HIGH", "CRITICAL"],
        ).astype(str)

        high_model = scored["supervised_score"] >= 0.75
        anomalous = scored["anomaly_score"] >= 0.80
        scored.loc[high_model, "reason_codes"] = scored.loc[high_model, "reason_codes"].apply(
            lambda value: _append_reason(value, "MODEL_HIGH_RISK")
        )
        scored.loc[anomalous, "reason_codes"] = scored.loc[anomalous, "reason_codes"].apply(
            lambda value: _append_reason(value, "BEHAVIORAL_ANOMALY")
        )
        scored.loc[scored["reason_codes"] == "", "reason_codes"] = "NO_MATERIAL_SIGNAL"
        return scored

    def top_supervised_drivers(self, limit: int = 15) -> pd.DataFrame:
        """Expose the largest absolute logistic coefficients for governance."""
        names = self.supervised.named_steps["processor"].get_feature_names_out()
        coefficients = self.supervised.named_steps["classifier"].coef_[0]
        drivers = pd.DataFrame({"feature": names, "coefficient": coefficients})
        drivers["absolute_coefficient"] = drivers["coefficient"].abs()
        return drivers.sort_values("absolute_coefficient", ascending=False).head(limit)


def _append_reason(existing: str, reason: str) -> str:
    return f"{existing}|{reason}" if existing else reason
