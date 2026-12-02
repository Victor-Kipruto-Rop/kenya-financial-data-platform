from __future__ import annotations

import math
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from src.warehouse.database import Warehouse


def _metric(value: float | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.000001"))


def record_quality_check(
    db_path: Path | str,
    *,
    dataset_name: str,
    check_name: str,
    dimension: str,
    records_evaluated: int,
    records_failed: int,
    threshold: float = 1.0,
    pipeline_run_id: str | None = None,
    boundary: str = "ingestion",
    details: str = "",
) -> dict:
    if not dataset_name.strip() or not check_name.strip() or not dimension.strip():
        raise ValueError("dataset_name, check_name and dimension must not be empty")
    if records_evaluated < 0:
        raise ValueError("records_evaluated must be zero or greater")
    if records_failed < 0 or records_failed > records_evaluated:
        raise ValueError("records_failed must be between zero and records_evaluated")
    if not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("threshold must be between zero and one")

    actual = 1.0 - (records_failed / records_evaluated) if records_evaluated else 0.0
    passed = actual >= threshold
    quality_run_id = str(uuid4())
    now = datetime.now(UTC).replace(tzinfo=None)
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO audit.data_quality_results
               (quality_run_id, pipeline_run_id, boundary, dataset_name, check_name,
                dimension, threshold, actual_value, passed, records_evaluated,
                records_failed, evaluated_at, details)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                quality_run_id,
                pipeline_run_id,
                boundary,
                dataset_name,
                check_name,
                dimension,
                _metric(threshold),
                _metric(actual),
                passed,
                records_evaluated,
                records_failed,
                now,
                details,
            ],
        )
    return {
        "quality_run_id": quality_run_id,
        "check_name": check_name,
        "passed": passed,
        "actual": actual,
        "threshold": threshold,
    }
