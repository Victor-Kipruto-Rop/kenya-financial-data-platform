from __future__ import annotations

from pathlib import Path
from typing import Callable

from src.common.config import DATA_RAW_DIR, DUCKDB_PATH
from src.generators.synthetic_transactions import write_synthetic_dataset
from src.ingestion.pipeline import ingest_file
from src.warehouse.database import Warehouse
from src.warehouse.transform import refresh_gold


def run_full_pipeline(
    count: int = 1000,
    seed: int = 42,
    formats: tuple[str, ...] = ("csv",),
    db_path: Path | str = DUCKDB_PATH,
) -> dict:
    """Execute the actual pipeline services without requiring Prefect."""
    generated = write_synthetic_dataset(DATA_RAW_DIR, count=count, seed=seed, formats=formats)
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    reports = [
        ingest_file(path, db_path=db_path, batch_size=500)
        for path in generated.values()
    ]
    gold = refresh_gold(db_path)
    return {"generated": {key: str(path) for key, path in generated.items()}, "ingestion": reports, "gold": gold}


try:
    from prefect import flow, task

    @task(retries=2, retry_delay_seconds=5)
    def generate_task(count: int, seed: int, formats: tuple[str, ...]) -> dict:
        generated = write_synthetic_dataset(DATA_RAW_DIR, count=count, seed=seed, formats=formats)
        return {key: str(path) for key, path in generated.items()}

    @task(retries=2, retry_delay_seconds=5)
    def ingest_task(files: dict, db_path: str) -> list[dict]:
        warehouse = Warehouse(db_path)
        warehouse.initialize()
        return [ingest_file(Path(path), db_path=db_path) for path in files.values()]

    @task
    def gold_task(db_path: str) -> dict:
        return refresh_gold(db_path)

    @flow(name="financial-data-full-pipeline")
    def prefect_full_pipeline(
        count: int = 1000,
        seed: int = 42,
        formats: tuple[str, ...] = ("csv",),
        db_path: str = str(DUCKDB_PATH),
    ) -> dict:
        generated = generate_task(count, seed, formats)
        ingestion = ingest_task(generated, db_path)
        gold = gold_task(db_path)
        return {"generated": generated, "ingestion": ingestion, "gold": gold}
except ImportError:
    prefect_full_pipeline = None
