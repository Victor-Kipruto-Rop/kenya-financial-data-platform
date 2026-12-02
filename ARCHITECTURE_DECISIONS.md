# Architecture Decisions

- DuckDB remains the local analytical warehouse.
- The existing single-file generator API remains compatible.
- Large runs use batch generation and incremental writers instead of a single million-record Python list.
- Logical identifiers are derived deterministically from seed and record index.
- Decimal values are used for reversal amounts and exact financial validation.
- Every run uses a unique `run_id=YYYYMMDD_HHMMSS_seed` directory.
- Reruns never overwrite an existing run directory.
- Parquet is the recommended format for large analytical datasets.
- Manifest and checksum values are written from actual execution data.
