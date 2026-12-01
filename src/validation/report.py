from pathlib import Path
import json

from src.warehouse.database import Warehouse


def build_quality_report(db_path: Path | str) -> dict:
    warehouse = Warehouse(db_path)
    with warehouse.connect() as connection:
        ingested = connection.execute("SELECT COUNT(*) FROM bronze.transactions").fetchone()[0]
        rejected = connection.execute("SELECT COUNT(*) FROM bronze.rejected_transactions").fetchone()[0]
        duplicates = connection.execute(
            "SELECT COALESCE(SUM(rows_duplicate), 0) FROM bronze.ingestion_runs"
        ).fetchone()[0]
        invalid = connection.execute(
            "SELECT COUNT(*) FROM silver.transactions WHERE validation_status = 'invalid'"
        ).fetchone()[0] if connection.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema='silver' AND table_name='transactions'"
        ).fetchone()[0] else 0
    return {
        "valid_records": ingested,
        "rejected_records": rejected,
        "duplicate_records": int(duplicates),
        "invalid_silver_records": invalid,
    }


def write_quality_report(db_path: Path | str, output_path: Path) -> dict:
    report = build_quality_report(db_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
