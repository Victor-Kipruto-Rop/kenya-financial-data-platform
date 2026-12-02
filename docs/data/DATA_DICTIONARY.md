# Data Dictionary

## Canonical transactions

The canonical schema is consumed directly by existing ingestion. Required fields: `transaction_id`, `transaction_type`, `sender`, `receiver`, `amount`, `fee`, `currency`, `transaction_status`, `transaction_timestamp`, `source_system`.

Extended fields include `transaction_reference`, `external_reference`, `customer_id`, `merchant_id`, `transaction_channel`, `initiated_at`, `completed_at`, `transaction_description`, `source_record_id`, and `created_at`.

## Financial rules

- Monetary fields use two-decimal exact representations.
- KES is the primary currency.
- Canonical amount and fee are non-negative in clean data; failed/negative anomaly scenarios remain traceable source anomalies.
- Successful events have completed timestamps.
- Original events remain present when reversals occur.
