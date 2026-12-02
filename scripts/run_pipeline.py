import argparse
import uuid
from datetime import UTC, datetime
from pathlib import Path

from src.common.config import (
    DATA_RAW_DIR,
    DUCKDB_PATH,
    FAKER_SEED,
    validate_local_config,
)
from src.generators.synthetic_transactions import write_synthetic_dataset
from src.ingestion.pipeline import ingest_file
from src.warehouse.database import Warehouse
from src.warehouse.transform import refresh_gold


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=FAKER_SEED)
    parser.add_argument("--formats", nargs="+", choices=["csv", "json", "jsonl", "parquet"], default=["csv"])
    parser.add_argument("--db-path", type=Path, default=DUCKDB_PATH)
    parser.add_argument("--skip-generate", action="store_true")
    args = parser.parse_args()
    validate_local_config()

    run_id = str(uuid.uuid4())
    warehouse = Warehouse(args.db_path)
    warehouse.initialize()
    started_at = datetime.now(UTC).replace(tzinfo=None)
    generated = {}
    if not args.skip_generate:
        DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
        generated = write_synthetic_dataset(
            DATA_RAW_DIR,
            count=args.count,
            seed=args.seed,
            formats=tuple(args.formats),
        )

    reports = []
    files_to_ingest = list(generated.values())
    if args.skip_generate:
        files_to_ingest = sorted(
            path for path in DATA_RAW_DIR.iterdir()
            if path.is_file() and path.suffix.lower() in {".csv", ".json", ".jsonl", ".parquet"}
        )
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO operations.pipeline_runs
               (run_id, flow_name, started_at, completed_at, status, source_files,
                rows_discovered, rows_ingested, rows_rejected, rows_duplicate)
               VALUES (?, 'local_pipeline', ?, NULL, 'running', 0, 0, 0, 0, 0)""",
            [run_id, started_at],
        )
    try:
        for index, path in enumerate(files_to_ingest):
            reports.append(
                ingest_file(
                    path,
                    db_path=args.db_path,
                    batch_size=500,
                    run_id=f"{run_id}-{index}",
                    pipeline_run_id=run_id,
                )
            )
        counts = refresh_gold(args.db_path)
        totals = {
            key: sum(report[key] for report in reports)
            for key in ("rows_discovered", "rows_ingested", "rows_rejected", "rows_duplicate")
        }
        with warehouse.connect() as connection:
            connection.execute(
                """UPDATE operations.pipeline_runs
                   SET completed_at=?, status='completed', source_files=?,
                       rows_discovered=?, rows_ingested=?, rows_rejected=?, rows_duplicate=?
                   WHERE run_id=?""",
                [datetime.now(UTC).replace(tzinfo=None), len(files_to_ingest), totals["rows_discovered"],
                 totals["rows_ingested"], totals["rows_rejected"], totals["rows_duplicate"], run_id],
            )
    except Exception as exc:
        with warehouse.connect() as connection:
            connection.execute(
                """UPDATE operations.pipeline_runs
                   SET completed_at=?, status='failed', error_message=? WHERE run_id=?""",
                [datetime.now(UTC).replace(tzinfo=None), str(exc), run_id],
            )
        raise
    print({
        "run_id": run_id,
        "generated_files": [str(path) for path in generated.values()],
        "ingestion": reports,
        "gold": counts,
    })


if __name__ == "__main__":
    main()
