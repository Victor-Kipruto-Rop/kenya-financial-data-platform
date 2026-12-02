# Data Generation Guide

## Generate

```bash
python -m src.generators.cli generate --records 1000
python -m src.generators.cli generate --records 10000 --format parquet
python -m src.generators.cli generate --records 100000 --profile clean
python -m src.generators.cli generate --records 1000000 --batch-size 50000 --format parquet
python -m src.generators.cli generate --records 1000000 --format parquet,csv,jsonl
```

## Validate

```bash
python -m src.generators.cli validate --run-id RUN_ID --root data/raw/generated
```

## Inspect Runs

```bash
python -m src.generators.cli runs
python -m src.generators.cli profiles
```

Each run is written to a unique directory. The manifest contains actual counts, timing, throughput, file names, sizes and SHA-256 checksums.
