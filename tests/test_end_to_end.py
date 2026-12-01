from src.generators.synthetic_transactions import write_synthetic_dataset
from src.ingestion.pipeline import ingest_file
from src.warehouse.database import Warehouse
from src.warehouse.transform import refresh_gold


def test_generation_ingestion_silver_gold(tmp_path):
    db_path = tmp_path / "financial.duckdb"
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    generated = write_synthetic_dataset(raw_dir, count=200, seed=123, formats=("csv",))

    report = ingest_file(generated["csv"], db_path=db_path, batch_size=50)
    gold = refresh_gold(db_path)

    assert report["rows_discovered"] == 200
    assert gold["fact_transactions"] > 0
    assert gold["daily_summaries"] > 0
    with Warehouse(db_path).connect() as connection:
        silver_count = connection.execute(
            "SELECT COUNT(*) FROM silver.transactions"
        ).fetchone()[0]
        fact_count = connection.execute(
            "SELECT COUNT(*) FROM gold.fact_transactions"
        ).fetchone()[0]
    assert silver_count == fact_count
