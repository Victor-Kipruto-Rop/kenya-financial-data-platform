# Ingestion Audit

CSV, JSON, JSONL and Parquet ingestion each passed direct format tests. Source registration, checksum, batch processing, bronze rejection, repeated-file deduplication and same-batch duplicate detection were exercised.

The isolated 1000-record acceptance test:
- CSV: 1000 discovered, 953 ingested, 46 rejected, 1 duplicate.
- JSON/JSONL/Parquet: 954 duplicates and 46 rejections each.
- Originals remained in the raw test directory and copies were created in the processed directory.

Repeated same-file ingestion avoids additional bronze transaction rows, and repeated transaction IDs within a batch are counted once. A malformed JSON test confirms failed-run status and exception propagation; mid-write process interruption and recovery remain unverified.
