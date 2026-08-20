-- Point-in-time features: every historical window excludes the current row.
CREATE OR REPLACE VIEW fraud_monitoring.transaction_features AS
SELECT
    current_tx.*,
    EXTRACT(HOUR FROM current_tx.event_timestamp)::INTEGER AS transaction_hour,
    (EXTRACT(HOUR FROM current_tx.event_timestamp) BETWEEN 0 AND 5)::INTEGER AS is_night,
    (current_tx.country <> current_tx.customer_home_country)::INTEGER AS is_foreign,
    COUNT(history.transaction_id) FILTER (
        WHERE history.event_timestamp >= current_tx.event_timestamp - INTERVAL '1 hour'
    ) AS velocity_count_1h,
    COALESCE(SUM(history.amount) FILTER (
        WHERE history.event_timestamp >= current_tx.event_timestamp - INTERVAL '1 hour'
    ), 0) AS velocity_amount_1h,
    COUNT(history.transaction_id) FILTER (
        WHERE history.event_timestamp >= current_tx.event_timestamp - INTERVAL '24 hours'
    ) AS velocity_count_24h,
    COALESCE(SUM(history.amount) FILTER (
        WHERE history.event_timestamp >= current_tx.event_timestamp - INTERVAL '24 hours'
    ), 0) AS velocity_amount_24h,
    AVG(history.amount) AS historical_amount_mean_30d,
    STDDEV_POP(history.amount) AS historical_amount_std_30d,
    COUNT(history.transaction_id) FILTER (
        WHERE history.merchant_category = current_tx.merchant_category
    )::NUMERIC / NULLIF(COUNT(history.transaction_id), 0) AS category_familiarity,
    COUNT(history.transaction_id) FILTER (
        WHERE history.merchant_id = current_tx.merchant_id
    )::NUMERIC / NULLIF(COUNT(history.transaction_id), 0) AS merchant_familiarity
FROM fraud_monitoring.transactions AS current_tx
LEFT JOIN fraud_monitoring.transactions AS history
    ON history.customer_id = current_tx.customer_id
   AND history.event_timestamp >= current_tx.event_timestamp - INTERVAL '30 days'
   AND (history.event_timestamp < current_tx.event_timestamp OR (
       history.event_timestamp = current_tx.event_timestamp
       AND history.transaction_id < current_tx.transaction_id
   ))
GROUP BY current_tx.transaction_id;

