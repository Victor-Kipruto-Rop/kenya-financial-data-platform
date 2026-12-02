# Data Generation Architecture

The generator produces a canonical stream of synthetic financial transactions and separately creates linked customer, merchant and reversal records.

```text
Configuration -> Batch Engine -> Incremental Writers -> Run Directory
                                  |                  |
                                  v                  v
                         CSV/JSON/JSONL/Parquet   Manifest + checksums
                                  |
                                  v
                             Validation
```

Transactions are generated in configurable batches. Writers append each batch and do not retain the complete canonical dataset in Python memory. Run output is isolated under a timestamped, seed-specific directory.
