import pandas as pd
import pytest

from fraud_engine.features import build_features


def _transactions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "transaction_id": ["TX-1", "TX-2", "TX-3"],
            "customer_id": ["C-1", "C-1", "C-1"],
            "event_timestamp": [
                "2025-01-01T10:00:00Z",
                "2025-01-01T10:30:00Z",
                "2025-01-02T12:00:00Z",
            ],
            "amount": [100.0, 300.0, 50.0],
            "merchant_id": ["M-1", "M-2", "M-1"],
            "merchant_category": ["grocery", "retail", "grocery"],
            "channel": ["pos", "ecommerce", "pos"],
            "country": ["BR", "US", "BR"],
            "customer_home_country": ["BR", "BR", "BR"],
            "is_card_present": [True, False, True],
            "is_fraud": [0, 1, 0],
        }
    )


def test_velocity_windows_exclude_current_transaction() -> None:
    featured = build_features(_transactions()).set_index("transaction_id")

    assert featured.loc["TX-1", "velocity_count_1h"] == 0
    assert featured.loc["TX-2", "velocity_count_1h"] == 1
    assert featured.loc["TX-2", "velocity_amount_1h"] == pytest.approx(100.0)
    assert featured.loc["TX-3", "velocity_count_24h"] == 0


def test_familiarity_uses_prior_activity_only() -> None:
    featured = build_features(_transactions()).set_index("transaction_id")

    assert featured.loc["TX-1", "category_familiarity"] == 0
    assert featured.loc["TX-2", "category_familiarity"] == 0
    assert featured.loc["TX-3", "category_familiarity"] == pytest.approx(0.5)
