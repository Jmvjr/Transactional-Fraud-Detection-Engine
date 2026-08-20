"""Synthetic transaction generation for reproducible demonstrations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

CATEGORIES = (
    "grocery",
    "fuel",
    "restaurant",
    "retail",
    "travel",
    "electronics",
    "gift_card",
    "gambling",
    "crypto",
)
COUNTRIES = ("BR", "US", "AR", "CL", "GB")
CHANNELS = ("pos", "ecommerce", "contactless", "atm")


@dataclass(frozen=True)
class SyntheticDataConfig:
    """Controls the scale and behavior of the sample dataset."""

    transactions: int = 8_000
    customers: int = 300
    fraud_rate: float = 0.035
    random_state: int = 42
    start_date: str = "2025-01-01"
    days: int = 120


DEFAULT_SYNTHETIC_CONFIG = SyntheticDataConfig()


def generate_transactions(config: SyntheticDataConfig = DEFAULT_SYNTHETIC_CONFIG) -> pd.DataFrame:
    """Generate labeled transactions with plausible fraud patterns.

    Labels are produced from an independent fraud scenario and are not a direct
    copy of any single feature, which keeps the example suitable for modeling.
    """
    if config.transactions < 1 or config.customers < 1:
        raise ValueError("transactions and customers must be positive")
    if not 0 < config.fraud_rate < 1:
        raise ValueError("fraud_rate must be between zero and one")

    rng = np.random.default_rng(config.random_state)
    customer_ids = np.array([f"CUS-{index:05d}" for index in range(config.customers)])
    customer_risk = rng.beta(2, 8, config.customers)
    customer_base_amount = rng.lognormal(mean=4.1, sigma=0.55, size=config.customers)

    selected = rng.integers(0, config.customers, config.transactions)
    seconds = rng.integers(0, config.days * 86_400, config.transactions)
    timestamps = pd.Timestamp(config.start_date, tz="UTC") + pd.to_timedelta(seconds, unit="s")
    is_fraud = rng.random(config.transactions) < (
        config.fraud_rate * (0.65 + 1.7 * customer_risk[selected])
    )

    category_probs = np.array([0.24, 0.13, 0.18, 0.17, 0.07, 0.08, 0.05, 0.04, 0.04])
    category = rng.choice(CATEGORIES, size=config.transactions, p=category_probs)
    channel = rng.choice(CHANNELS, size=config.transactions, p=[0.42, 0.36, 0.16, 0.06])
    country = rng.choice(COUNTRIES, size=config.transactions, p=[0.83, 0.07, 0.04, 0.03, 0.03])
    amount = rng.lognormal(
        mean=np.log(customer_base_amount[selected]), sigma=0.65, size=config.transactions
    )

    fraud_indices = np.flatnonzero(is_fraud)
    if len(fraud_indices):
        amount[fraud_indices] *= rng.uniform(3.0, 12.0, len(fraud_indices))
        category[fraud_indices] = rng.choice(
            ["electronics", "gift_card", "gambling", "crypto"], len(fraud_indices)
        )
        channel[fraud_indices] = rng.choice(["ecommerce", "atm"], len(fraud_indices))
        foreign_mask = rng.random(len(fraud_indices)) < 0.55
        country[fraud_indices[foreign_mask]] = rng.choice(
            ["US", "AR", "CL", "GB"], foreign_mask.sum()
        )

    frame = pd.DataFrame(
        {
            "transaction_id": [f"TXN-{index:08d}" for index in range(config.transactions)],
            "customer_id": customer_ids[selected],
            "event_timestamp": timestamps,
            "amount": np.round(amount, 2),
            "merchant_id": [
                f"MER-{value:04d}" for value in rng.integers(0, 600, config.transactions)
            ],
            "merchant_category": category,
            "channel": channel,
            "country": country,
            "customer_home_country": "BR",
            "is_card_present": channel == "pos",
            "is_fraud": is_fraud.astype(int),
        }
    )
    return frame.sort_values(["event_timestamp", "transaction_id"]).reset_index(drop=True)


def save_transactions(frame: pd.DataFrame, destination: str | Path) -> Path:
    """Persist transactions as an ingestion-ready CSV file."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return path
