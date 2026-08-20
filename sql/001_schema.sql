-- PostgreSQL schema for transactions, model decisions, and investigator feedback.
CREATE SCHEMA IF NOT EXISTS fraud_monitoring;

CREATE TABLE IF NOT EXISTS fraud_monitoring.transactions (
    transaction_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL,
    event_timestamp TIMESTAMPTZ NOT NULL,
    amount NUMERIC(18, 2) NOT NULL CHECK (amount > 0),
    merchant_id VARCHAR(32) NOT NULL,
    merchant_category VARCHAR(64) NOT NULL,
    channel VARCHAR(32) NOT NULL,
    country CHAR(2) NOT NULL,
    customer_home_country CHAR(2) NOT NULL,
    is_card_present BOOLEAN NOT NULL,
    is_fraud SMALLINT CHECK (is_fraud IN (0, 1)),
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_customer_time
    ON fraud_monitoring.transactions (customer_id, event_timestamp);

CREATE TABLE IF NOT EXISTS fraud_monitoring.alerts (
    alert_id BIGSERIAL PRIMARY KEY,
    transaction_id VARCHAR(32) NOT NULL REFERENCES fraud_monitoring.transactions(transaction_id),
    model_version VARCHAR(64) NOT NULL,
    risk_score NUMERIC(8, 6) NOT NULL CHECK (risk_score BETWEEN 0 AND 1),
    priority VARCHAR(16) NOT NULL CHECK (priority IN ('MONITOR', 'HIGH', 'CRITICAL')),
    reason_codes TEXT NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'OPEN',
    disposition VARCHAR(32),
    assigned_to VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMPTZ,
    UNIQUE (transaction_id, model_version)
);

