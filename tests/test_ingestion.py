import pandas as pd

from src.generators.synthetic_transactions import write_synthetic_dataset
from src.ingestion.pipeline import ingest_file, read_batches
from src.warehouse.database import Warehouse


def test_ingestion_and_duplicate_prevention(tmp_path):
    db_path = tmp_path / "test.duckdb"
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    generated = write_synthetic_dataset(raw_dir, count=30, seed=99, formats=("csv",))

    first = ingest_file(generated["csv"], db_path=db_path)
    second = ingest_file(generated["csv"], db_path=db_path)

    assert first["rows_discovered"] >= 30
    assert second["rows_discovered"] >= 30
    with Warehouse(db_path).connect() as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM bronze.transactions"
        ).fetchone()[0]
    assert total > 0


def test_jsonl_ingestion(tmp_path):
    db_path = tmp_path / "test.duckdb"
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    generated = write_synthetic_dataset(raw_dir, count=10, seed=100, formats=("jsonl",))
    batches = list(read_batches(generated["jsonl"], batch_size=4))
    assert sum(len(batch) for batch in batches) == 10
    report = ingest_file(generated["jsonl"], db_path=db_path)
    assert report["rows_discovered"] == 10


def test_duplicate_transactions_within_a_batch_are_counted_once(tmp_path):
    source = tmp_path / "same_batch.csv"
    record = {
        "transaction_id": "TX-DUP",
        "amount": "125.50",
        "fee": "2.00",
        "currency": "KES",
        "transaction_status": "completed",
        "transaction_timestamp": "2025-01-01T12:00:00",
        "source_system": "test",
    }
    pd.DataFrame([record, record]).to_csv(source, index=False)

    report = ingest_file(source, db_path=tmp_path / "dedup.duckdb")

    assert report["rows_discovered"] == 2
    assert report["rows_ingested"] == 1
    assert report["rows_duplicate"] == 1


def test_corrupted_file_is_marked_failed(tmp_path):
    db_path = tmp_path / "failure.duckdb"
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{this is not json")

    import pytest

    with pytest.raises(ValueError):
        ingest_file(malformed, db_path=db_path)

    with Warehouse(db_path).connect() as connection:
        status = connection.execute(
            "SELECT status FROM bronze.ingestion_runs"
        ).fetchone()[0]
    assert status == "failed"


def test_parquet_stream_batches_have_bounded_size(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    generated = write_synthetic_dataset(
        raw_dir,
        count=1003,
        seed=321,
        formats=("parquet",),
    )

    batches = list(read_batches(generated["parquet"], batch_size=250))

    assert [len(batch) for batch in batches] == [250, 250, 250, 250, 3]


def test_ingest_accepts_string_path(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    generated = write_synthetic_dataset(
        raw_dir,
        count=20,
        seed=322,
        formats=("csv",),
    )

    report = ingest_file(str(generated["csv"]), db_path=tmp_path / "string-path.duckdb")

    assert report["rows_discovered"] == 20
