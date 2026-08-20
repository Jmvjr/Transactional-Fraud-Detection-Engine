"""Deterministic compliance rules and human-readable reason codes."""

from __future__ import annotations

import pandas as pd

from fraud_engine.config import RuleConfig

RULE_COLUMNS = {
    "HIGH_AMOUNT": "rule_high_amount",
    "RAPID_SUCCESSION": "rule_rapid_succession",
    "HIGH_DAILY_VALUE": "rule_high_daily_value",
    "PROFILE_DEVIATION": "rule_profile_deviation",
    "RISKY_CATEGORY": "rule_risky_category",
    "FOREIGN_NIGHT_TRANSACTION": "rule_foreign_night",
}
DEFAULT_RULE_CONFIG = RuleConfig()


def apply_rules(frame: pd.DataFrame, config: RuleConfig = DEFAULT_RULE_CONFIG) -> pd.DataFrame:
    """Attach binary controls, a normalized score, and auditable reason codes."""
    result = frame.copy()
    result["rule_high_amount"] = result["amount"] >= config.high_amount
    result["rule_rapid_succession"] = result["velocity_count_1h"] >= config.velocity_count_1h
    result["rule_high_daily_value"] = (
        result["velocity_amount_24h"] + result["amount"] >= config.velocity_amount_24h
    )
    result["rule_profile_deviation"] = result["amount_zscore_30d"] >= config.amount_zscore
    result["rule_risky_category"] = result["merchant_category"].isin(config.risky_categories)
    result["rule_foreign_night"] = result["is_foreign"].astype(bool) & result["is_night"].astype(
        bool
    )

    rule_fields = list(RULE_COLUMNS.values())
    weights = pd.Series(
        {
            "rule_high_amount": 0.20,
            "rule_rapid_succession": 0.20,
            "rule_high_daily_value": 0.15,
            "rule_profile_deviation": 0.20,
            "rule_risky_category": 0.15,
            "rule_foreign_night": 0.10,
        }
    )
    result["rule_score"] = result[rule_fields].astype(float).mul(weights).sum(axis=1)
    inverse_names = {column: reason for reason, column in RULE_COLUMNS.items()}
    result["reason_codes"] = result[rule_fields].apply(
        lambda row: "|".join(inverse_names[column] for column in rule_fields if row[column]), axis=1
    )
    return result
