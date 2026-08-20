"""Leakage-safe feature engineering for transactions."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fraud_engine.config import FeatureConfig, RuleConfig
from fraud_engine.validation import validate_transactions

MODEL_FEATURES = [
    "amount",
    "amount_log",
    "hour",
    "is_night",
    "is_foreign",
    "is_card_present",
    "velocity_count_1h",
    "velocity_amount_1h",
    "velocity_count_24h",
    "velocity_amount_24h",
    "historical_amount_mean_30d",
    "historical_amount_std_30d",
    "amount_zscore_30d",
    "category_familiarity",
    "merchant_familiarity",
    "merchant_category",
    "channel",
    "country",
]
DEFAULT_FEATURE_CONFIG = FeatureConfig()
DEFAULT_RULE_CONFIG = RuleConfig()


def _add_customer_windows(group: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
    """Calculate past-only rolling statistics for a single customer."""
    ordered = group.sort_values(["event_timestamp", "transaction_id"]).copy()
    amounts = pd.Series(
        ordered["amount"].to_numpy(), index=pd.DatetimeIndex(ordered["event_timestamp"])
    )

    for suffix, window in (("1h", config.short_window), ("24h", config.long_window)):
        rolled = amounts.rolling(window, closed="left")
        ordered[f"velocity_count_{suffix}"] = rolled.count().fillna(0).to_numpy()
        ordered[f"velocity_amount_{suffix}"] = rolled.sum().fillna(0).to_numpy()

    history = amounts.rolling(config.history_window, closed="left")
    ordered["historical_amount_mean_30d"] = history.mean().to_numpy()
    ordered["historical_amount_std_30d"] = history.std(ddof=0).to_numpy()
    return ordered


def build_features(
    frame: pd.DataFrame,
    config: FeatureConfig = DEFAULT_FEATURE_CONFIG,
    rule_config: RuleConfig = DEFAULT_RULE_CONFIG,
) -> pd.DataFrame:
    """Create behavioral, velocity, merchant, and temporal features.

    All customer aggregates exclude the current transaction. This preserves the
    point-in-time semantics required for a production risk decision.
    """
    validated = validate_transactions(frame, require_label="is_fraud" in frame.columns)
    customer_frames = [
        _add_customer_windows(group, config)
        for _, group in validated.groupby("customer_id", sort=False)
    ]
    featured = pd.concat(customer_frames, ignore_index=True)

    featured = featured.sort_values(["event_timestamp", "transaction_id"]).reset_index(drop=True)
    prior_customer_count = featured.groupby("customer_id").cumcount()
    prior_category_count = featured.groupby(["customer_id", "merchant_category"]).cumcount()
    prior_merchant_count = featured.groupby(["customer_id", "merchant_id"]).cumcount()
    denominator = prior_customer_count.replace(0, np.nan)

    featured["category_familiarity"] = (prior_category_count / denominator).fillna(0.0)
    featured["merchant_familiarity"] = (prior_merchant_count / denominator).fillna(0.0)
    featured["hour"] = featured["event_timestamp"].dt.hour
    featured["is_night"] = featured["hour"].between(0, 5).astype(int)
    featured["is_foreign"] = (featured["country"] != featured["customer_home_country"]).astype(int)
    featured["is_risky_category"] = (
        featured["merchant_category"].isin(rule_config.risky_categories).astype(int)
    )
    featured["amount_log"] = np.log1p(featured["amount"])

    history_count = featured.groupby("customer_id").cumcount()
    reliable_history = history_count >= config.minimum_history
    standard_deviation = featured["historical_amount_std_30d"].replace(0, np.nan)
    zscore = (featured["amount"] - featured["historical_amount_mean_30d"]) / standard_deviation
    featured["amount_zscore_30d"] = zscore.where(reliable_history, 0).fillna(0).clip(-10, 10)
    return featured
