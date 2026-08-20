# BI Monitoring Specification

## Executive overview

Display transaction count and value, alert count and rate, confirmed fraud value, precision, recall after label maturity, and average handling time. Provide daily trends with comparisons to the previous period.

## Alert operations

Provide a sortable queue with transaction, customer token, timestamp, amount, risk score, priority, reasons, status, assignee, and age. Filters should include date, priority, reason, category, channel, country, model version, and disposition.

## Signal effectiveness

Compare alert volume and confirmed-fraud rate by reason code, risk band, merchant category, channel, and geography. Show a score distribution split by outcome and a precision/recall threshold curve for model-risk review.

## Model health

Monitor missingness, unseen-category frequency, feature drift, score drift, alert-rate drift, label maturity, and performance by customer segment. Clearly distinguish provisional operational metrics from mature outcome metrics.

## Access and privacy

Use row-level security for investigator teams, tokenized customer identifiers, export restrictions, and auditable access. Management views should default to aggregates; transaction detail should be limited to authorized case handlers.

