# Final Dataset Report

## Requirements and design

- IMPLEMENTED: project-derived requirements matrix and data architecture.
- IMPLEMENTED: canonical and linked source datasets.
- IMPLEMENTED: deterministic batch generation and isolated run directories.
- IMPLEMENTED: manifest, SHA-256 checksums, and independent validation.
- IMPLEMENTED: relationship generation for customers, merchants, bank postings, merchant payments, reversals, settlements and exceptions.

## Verified 1,000-record clean ecosystem run

Actual row counts:

- Canonical transactions: 1,000
- Customers: 100
- Merchants: 20
- Reversals: 162
- Bank transactions: 728
- Merchant payments: 843
- Reconciliation exceptions: 20
- Settlements: 2

The run completed, wrote nine ecosystem files plus the manifest, and passed standalone validation.

## Test status

- Full pytest suite: 47 passed.
- Complete ecosystem CLI generation: TESTED.
- Independent validation: VERIFIED for the clean 1,000-record run.
- Million-record disk-backed ecosystem generation: VERIFIED for generation and independent validation.
- Million-record ecosystem ingestion: NOT VERIFIED; the existing row-at-a-time ingestion pass exceeded a 39-minute resource bound.
- Live Snowflake and Prefect server integration: NOT VERIFIED due external environment dependencies.
