# Project Data Requirements

The existing platform requires one canonical transaction feed for Bronze ingestion and a set of linked source datasets for reconciliation and operational testing.

| Component | Required data |
|---|---|
| Synthetic generator | Canonical transactions plus customers, merchants, bank postings, merchant payments, reversals, settlements and reconciliation exceptions |
| Ingestion | CSV, JSON, JSONL or Parquet transaction files with stable IDs and Bronze-compatible fields |
| Bronze | Immutable source payload, source filename, ingestion timestamp and provenance |
| Validation | Required fields, positive amounts, non-negative fees, KES/USD currencies and valid timestamps/statuses |
| Silver | Standardized valid records and explicit validation status |
| Gold | Valid fact rows and daily transaction summary dimensions |
| Reconciliation | Shared transaction references, amounts, currencies and timestamps |
| dbt | Bronze transaction schema as its source |
| Dashboard | Gold fact and daily summary tables plus quality and reconciliation audit tables |
| Prefect | Repeatable run/configuration inputs and persistent pipeline execution records |
