# Warehouse Architecture

- `bronze`: source-shaped records, rejected records, source-file checksums, ingestion runs.
- `silver`: standardized and validation-classified transactions.
- `gold`: transaction facts, date/type/source dimensions, and daily summaries.

Monetary fields use `DECIMAL(18,2)` and aggregate totals use `DECIMAL(38,2)`.
