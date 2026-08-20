import pandas as pd
import pytest

from fraud_engine.data import SyntheticDataConfig, generate_transactions
from fraud_engine.validation import DataValidationError, validate_transactions


def test_validation_normalizes_timestamp_and_preserves_rows() -> None:
    frame = generate_transactions(SyntheticDataConfig(transactions=20, customers=4))
    validated = validate_transactions(frame, require_label=True)

    assert len(validated) == 20
    assert isinstance(validated.loc[0, "event_timestamp"], pd.Timestamp)
    assert validated["event_timestamp"].dt.tz is not None


def test_validation_rejects_duplicate_transaction_ids() -> None:
    frame = generate_transactions(SyntheticDataConfig(transactions=10, customers=2))
    frame.loc[1, "transaction_id"] = frame.loc[0, "transaction_id"]

    with pytest.raises(DataValidationError, match="unique"):
        validate_transactions(frame)


def test_validation_rejects_missing_columns() -> None:
    frame = generate_transactions(SyntheticDataConfig(transactions=10, customers=2)).drop(
        columns="amount"
    )

    with pytest.raises(DataValidationError, match="amount"):
        validate_transactions(frame)
