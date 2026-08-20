"""Input contract checks for transactional data."""

from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = {
    "transaction_id",
    "customer_id",
    "event_timestamp",
    "amount",
    "merchant_id",
    "merchant_category",
    "channel",
    "country",
    "customer_home_country",
    "is_card_present",
}


class DataValidationError(ValueError):
    """Raised when input data does not satisfy the transaction contract."""


def validate_transactions(frame: pd.DataFrame, require_label: bool = False) -> pd.DataFrame:
    """Validate and normalize a transaction dataset without mutating the input."""
    required = REQUIRED_COLUMNS | ({"is_fraud"} if require_label else set())
    missing = sorted(required - set(frame.columns))
    if missing:
        raise DataValidationError(f"missing required columns: {', '.join(missing)}")
    if frame.empty:
        raise DataValidationError("transaction dataset must not be empty")
    if frame["transaction_id"].duplicated().any():
        raise DataValidationError("transaction_id must be unique")

    validated = frame.copy()
    try:
        validated["event_timestamp"] = pd.to_datetime(
            validated["event_timestamp"], utc=True, errors="raise"
        )
        validated["amount"] = pd.to_numeric(validated["amount"], errors="raise")
    except (TypeError, ValueError) as exc:
        raise DataValidationError(f"invalid timestamp or amount: {exc}") from exc

    if validated["amount"].isna().any() or (validated["amount"] <= 0).any():
        raise DataValidationError("amount must contain positive, non-null values")
    if validated[list(REQUIRED_COLUMNS - {"amount", "event_timestamp"})].isna().any().any():
        raise DataValidationError("required transaction fields must not be null")
    if require_label and not set(validated["is_fraud"].dropna().unique()).issubset({0, 1}):
        raise DataValidationError("is_fraud must be binary")

    return validated.sort_values(["event_timestamp", "transaction_id"]).reset_index(drop=True)
