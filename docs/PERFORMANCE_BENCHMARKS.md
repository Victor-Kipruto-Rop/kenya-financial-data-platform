# Performance Benchmarks

Run the automated benchmark suite:

```bash
make benchmark
```

The suite generates 10,000, 100,000 and 1,000,000 records in-process. Output is measured by pytest and must not be claimed unless the command succeeds on the actual host.

For a disk-backed million-record run:

```bash
python -m src.generators.cli generate --records 1000000 --batch-size 50000 --format parquet
```

## Actual million-record acceptance run

Recorded 2026-12-02 on this host:

- CPU: AMD Ryzen 7 PRO 3700U, 8 logical processors
- Memory: 12 GiB physical RAM
- Python: 3.14.4
- Seed: 4242
- Profile: clean
- Batch size: 50,000
- Format: Parquet
- Canonical transactions: 1,000,000
- Generation duration: 648.401 seconds
- Generation throughput: 1,542 records/second
- Peak resident memory: 895,748 KiB (approximately 875 MiB)
- Traced Python peak: 320,209,144 bytes
- Run disk usage: 191,467,852 bytes
- Output file count: 10
- Standalone validation: PASS

Measured row counts from the manifest:

- Canonical transactions: 1,000,000
- Customers: 10,000
- Merchants: 2,000
- Reversals: 167,375
- Bank transactions: 720,319
- Merchant payments: 849,612
- Reconciliation exceptions: 24,890
- Settlements: 1

The million-record canonical data was not ingested into the warehouse in this acceptance pass: the existing ingestion implementation performs row-at-a-time insert and duplicate operations and exceeded a 39-minute resource-bound verification window. This is recorded as a performance defect, not treated as successful end-to-end million-row ingestion.

## Post-refactor 100k ingestion benchmark

Recorded 2026-12-02 after replacing Parquet whole-table slicing and row-at-a-time SQL inserts with bounded Arrow batches and executemany inserts:

- Canonical records: 100,000
- Ingestion elapsed: 328.49 seconds
- Peak resident memory: 449,336 KiB
- Rows ingested: 95,907
- Rows rejected: 3,658
- Rows duplicated: 435

This benchmark confirms the refactor works at integration scale, but it does not establish a verified million-record ingestion baseline.
