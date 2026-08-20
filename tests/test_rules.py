from fraud_engine.data import SyntheticDataConfig, generate_transactions
from fraud_engine.features import build_features
from fraud_engine.rules import apply_rules


def test_rule_score_and_reason_codes_are_consistent() -> None:
    frame = build_features(generate_transactions(SyntheticDataConfig(transactions=30, customers=3)))
    frame.loc[0, ["amount", "velocity_count_1h", "merchant_category"]] = [2500.0, 8, "crypto"]
    scored = apply_rules(frame)

    assert 0 <= scored.loc[0, "rule_score"] <= 1
    assert "HIGH_AMOUNT" in scored.loc[0, "reason_codes"]
    assert "RAPID_SUCCESSION" in scored.loc[0, "reason_codes"]
    assert "RISKY_CATEGORY" in scored.loc[0, "reason_codes"]
