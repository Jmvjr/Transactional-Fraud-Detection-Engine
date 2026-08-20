# Data Dictionary

## Input contract

| Field | Type | Required | Description |
|---|---|---:|---|
| `transaction_id` | string | yes | Unique and immutable transaction identifier |
| `customer_id` | string | yes | Tokenized customer identifier |
| `event_timestamp` | ISO-8601 timestamp | yes | Transaction event time; normalized to UTC |
| `amount` | positive decimal | yes | Transaction value in the reporting currency |
| `merchant_id` | string | yes | Merchant identifier |
| `merchant_category` | string | yes | Normalized merchant category |
| `channel` | string | yes | `pos`, `ecommerce`, `contactless`, or `atm` in sample data |
| `country` | ISO alpha-2 string | yes | Transaction country |
| `customer_home_country` | ISO alpha-2 string | yes | Customer profile country |
| `is_card_present` | boolean | yes | Whether the physical card was present |
| `is_fraud` | 0/1 | training only | Confirmed outcome used as the supervised label |

## Principal derived fields

| Field | Meaning |
|---|---|
| `velocity_count_1h` | Prior customer transactions in the last hour |
| `velocity_amount_24h` | Prior customer value in the last 24 hours |
| `amount_zscore_30d` | Current amount deviation from the trailing profile |
| `category_familiarity` | Prior share of customer activity in the category |
| `merchant_familiarity` | Prior share of customer activity at the merchant |
| `supervised_score` | Estimated class probability from logistic regression |
| `anomaly_score` | Normalized behavioral outlier score, not a probability |
| `rule_score` | Weighted deterministic-control score |
| `risk_score` | Weighted hybrid score used for prioritization |
| `reason_codes` | Pipe-delimited evidence explaining material signals |

The sample assumes a single reporting currency. A production contract must include original currency, exchange rate, processor status, and event/ingestion timestamps.

