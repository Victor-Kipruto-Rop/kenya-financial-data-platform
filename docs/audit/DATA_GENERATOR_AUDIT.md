# Data Generator Audit

Seeded generation is reproducible. Four formats were generated and ingested: CSV, JSON, JSONL, and Parquet.

Amounts and fees were changed from binary floats to exact two-decimal `Decimal` values. Generated JSON and JSONL use `default=str`; CSV and Parquet preserve decimal values.

Observed:
- 100-record format test passed.
- 1,000-record four-format isolated acceptance pipeline passed.
- 10k, 100k and 1m generation tests passed.
- Datasets contain intended anomalies and duplicate behavior.

The 1m test only exercised in-memory generation, not 1m-row ingestion/warehouse loading.
