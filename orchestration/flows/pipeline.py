from __future__ import annotations

import uuid

from src.common.config import DATA_RAW_DIR, DUCKDB_PATH, FAKER_SEED
from src.generators.synthetic_transactions import write_synthetic_dataset
from src.ingestion.pipeline import ingest_file
from src.warehouse.transform import refresh_gold

try:
    from prefect import flow, task
except ImportError:
    flow = task = None


def _generation(count: int, seed: int, formats: tuple[str, ...]):
    DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
    return write_synthetic_dataset(DATA_RAW_DIR, count=count, seed=seed, formats=formats)


def run_full_pipeline(
    count: int = 1000,
    seed: int = FAKER_SEED,
    formats: tuple[str, ...] = ("csv",),
) -> dict:
    run_id = str(uuid.uuid4())
    generated = _generation(count, seed, formats)
    reports = [ingest_file(path, run_id=f"{run_id}-{index}", pipeline_run_id=run_id)
               for index, path in enumerate(generated.values())]
    gold = refresh_gold(DUCKDB_PATH)
    return {"run_id": run_id, "ingestion": reports, "gold": gold}


if flow and task:
    generate_task = task(retries=2, retry_delay_seconds=5)(_generation)
    ingest_task = task(retries=2, retry_delay_seconds=5)(ingest_file)
    gold_task = task(retries=1)(_refresh_gold := refresh_gold)

    @flow(name="financial-full-initial-load")
    def financial_full_initial_load(count: int = 1000, seed: int = FAKER_SEED):
        generated = generate_task(count, seed, ("csv",))
        reports = [ingest_task(path, run_id=str(uuid.uuid4())) for path in generated.values()]
        return {"ingestion": reports, "gold": gold_task(DUCKDB_PATH)}
