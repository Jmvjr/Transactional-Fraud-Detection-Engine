"""Central configuration for feature engineering and risk scoring."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FeatureConfig:
    """Parameters governing time-aware transactional features."""

    short_window: str = "1h"
    long_window: str = "24h"
    history_window: str = "30D"
    minimum_history: int = 3


@dataclass(frozen=True)
class ModelConfig:
    """Parameters for the hybrid supervised and anomaly models."""

    test_fraction: float = 0.25
    random_state: int = 42
    anomaly_contamination: float = 0.03
    supervised_weight: float = 0.70
    anomaly_weight: float = 0.15
    rule_weight: float = 0.15
    alert_threshold: float = 0.65


@dataclass(frozen=True)
class RuleConfig:
    """Thresholds for deterministic, auditable risk signals."""

    high_amount: float = 1500.0
    velocity_count_1h: int = 5
    velocity_amount_24h: float = 5000.0
    amount_zscore: float = 3.0
    risky_categories: frozenset[str] = field(
        default_factory=lambda: frozenset({"crypto", "gambling", "gift_card"})
    )
