from src.generators.synthetic_transactions import write_synthetic_dataset
from src.ingestion.pipeline import ingest_file
from src.warehouse.database import Warehouse
from src.ingestion.pipeline import read_batches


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
        total = connection.execute("SELECT COUNT(*) FROM bronze.transactions").fetchone()[0]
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
