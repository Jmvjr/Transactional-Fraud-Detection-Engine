-- Daily alert volume, confirmed fraud rate, and average handling time.
SELECT
    DATE_TRUNC('day', created_at) AS alert_day,
    COUNT(*) AS alert_count,
    COUNT(*) FILTER (WHERE priority = 'CRITICAL') AS critical_alerts,
    AVG(risk_score) AS average_risk_score,
    AVG((disposition = 'CONFIRMED_FRAUD')::INTEGER) FILTER (WHERE disposition IS NOT NULL)
        AS confirmed_fraud_rate,
    AVG(EXTRACT(EPOCH FROM (resolved_at - created_at)) / 3600.0)
        FILTER (WHERE resolved_at IS NOT NULL) AS average_handling_hours
FROM fraud_monitoring.alerts
GROUP BY 1
ORDER BY 1;

-- Review outcomes by reason code.
SELECT
    reason_code,
    COUNT(*) AS reviewed_alerts,
    AVG((disposition = 'CONFIRMED_FRAUD')::INTEGER) AS precision_proxy
FROM fraud_monitoring.alerts
CROSS JOIN LATERAL UNNEST(STRING_TO_ARRAY(reason_codes, '|')) AS reason_code
WHERE disposition IS NOT NULL
GROUP BY reason_code
ORDER BY reviewed_alerts DESC;

