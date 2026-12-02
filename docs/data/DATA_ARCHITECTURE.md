# Data Architecture

Canonical synthetic events are generated in bounded batches. Source representations and linked entities are derived from those events:

```text
Customers / Merchants
          |
          v
Canonical Transactions -> Bank Transactions
          |                 Merchant Payments
          |                       |
          v                       v
      Reversals             Settlements
          |
          v
Reconciliation Exceptions
```

Generated runs are isolated under `data/raw/generated/run_id=<run id>/`. High-volume data uses incremental Parquet/CSV/JSON/JSONL writers. The existing ingestion pipeline consumes canonical transaction files and writes Bronze/Silver/Gold warehouse layers.
