# Transaction Schema

| Field | Type | Description |
|---|---|---|
| transaction_id | VARCHAR | Synthetic unique identifier |
| transaction_type | VARCHAR | Deposit, withdrawal, payment, transfer, merchant payment, or reversal |
| sender | VARCHAR | Synthetic sender or `SYSTEM` |
| receiver | VARCHAR | Synthetic receiver |
| amount | DECIMAL(18,2) | Positive transaction amount |
| fee | DECIMAL(18,2) | Non-negative fee |
| currency | VARCHAR | ISO-style currency code |
| transaction_status | VARCHAR | completed, failed, reversed, or pending |
| transaction_timestamp | TIMESTAMP | Transaction occurrence time |
| source_system | VARCHAR | Synthetic source system |
| ingestion_timestamp | TIMESTAMP | Bronze ingestion time |
| source_filename | VARCHAR | Source lineage |
| raw_source_payload | VARCHAR | Original JSON representation |
