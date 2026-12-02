from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

from src.common.config import (
    DATA_PROCESSED_DIR,
    DATA_REJECTED_DIR,
    DUCKDB_PATH,
    PIPELINE_LOG_LEVEL,
)
from src.common.logging_config import get_logger
from src.validation.quality import record_quality_check
from src.validation.rules import validate_record
from src.warehouse.database import Warehouse

logger = get_logger("ingestion", PIPELINE_LOG_LEVEL)


def discover_files(directory: Path, suffixes: set[str] | None = None) -> list[Path]:
    suffixes = suffixes or {".csv", ".json", ".jsonl", ".parquet"}
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in suffixes
    )


def read_batches(path: Path, batch_size: int = 1000) -> Iterator[pd.DataFrame]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        yield from pd.read_csv(path, chunksize=batch_size)
    elif suffix == ".parquet":
        import pyarrow.parquet as pq

        parquet_file = pq.ParquetFile(path)
        for record_batch in parquet_file.iter_batches(batch_size=batch_size):
            yield record_batch.to_pandas()
    elif suffix == ".json":
        frame = pd.read_json(path)
        for start in range(0, len(frame), batch_size):
            yield frame.iloc[start : start + batch_size]
    elif suffix == ".jsonl":
        frame = pd.read_json(path, lines=True)
        for start in range(0, len(frame), batch_size):
            yield frame.iloc[start : start + batch_size]
    else:
        raise ValueError(f"Unsupported input format: {suffix}")


def _timestamp(value) -> datetime | None:
    try:
        return pd.Timestamp(value).to_pydatetime()
    except (TypeError, ValueError):
        return None


def _decimal(value) -> Decimal | None:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def file_checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ingest_file(
    path: Path,
    db_path: Path | str = DUCKDB_PATH,
    batch_size: int = 1000,
    run_id: str | None = None,
    pipeline_run_id: str | None = None,
) -> dict:
    path = Path(path)
    run_id = run_id or str(uuid.uuid4())
    pipeline_run_id = pipeline_run_id or run_id
    started_at = datetime.now(UTC).replace(tzinfo=None)
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    counters = {
        "rows_discovered": 0,
        "rows_ingested": 0,
        "rows_rejected": 0,
        "rows_duplicate": 0,
    }

    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    DATA_REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    with warehouse.connect() as connection:
        try:
            checksum = file_checksum(path)
            connection.execute(
                """INSERT INTO operations.source_files
                   (file_checksum, source_filename, source_format, file_size_bytes,
                    first_seen_at, last_ingestion_run_id)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT (file_checksum) DO UPDATE SET
                       source_filename=excluded.source_filename,
                       last_ingestion_run_id=excluded.last_ingestion_run_id""",
                [
                    checksum,
                    path.name,
                    path.suffix.lower().lstrip("."),
                    path.stat().st_size,
                    datetime.now(UTC).replace(tzinfo=None),
                    run_id,
                ],
            )
            connection.execute(
                """INSERT INTO bronze.ingestion_runs
                   (run_id, pipeline_run_id, source_filename, source_format, rows_discovered, rows_ingested,
                    rows_rejected, rows_duplicate, started_at, completed_at, status)
                   VALUES (?, ?, ?, ?, 0, 0, 0, 0, ?, NULL, 'running')""",
                [
                    run_id,
                    pipeline_run_id,
                    path.name,
                    path.suffix.lower().lstrip("."),
                    started_at,
                ],
            )

            for batch in read_batches(path, batch_size):
                batch = batch.where(pd.notna(batch), None)
                accepted_rows: list[tuple] = []
                rejected_rows: list[tuple] = []
                batch_seen_ids: set[str] = set()
                for raw_record in batch.to_dict(orient="records"):
                    counters["rows_discovered"] += 1
                    valid, failures = validate_record(raw_record)
                    transaction_id = raw_record.get("transaction_id")

                    if not valid:
                        rejection_id = str(uuid.uuid4())
                        rejected_rows.append(
                            (
                                rejection_id,
                                path.name,
                                pipeline_run_id,
                                "; ".join(failures),
                                datetime.now(UTC).replace(tzinfo=None),
                                json.dumps(raw_record, default=str),
                            )
                        )
                        counters["rows_rejected"] += 1
                        continue

                    timestamp = _timestamp(raw_record["transaction_timestamp"])
                    amount = _decimal(raw_record["amount"])
                    fee = _decimal(raw_record["fee"])
                    if timestamp is None or amount is None or fee is None:
                        continue
                    normalized_id = str(transaction_id)
                    if normalized_id in batch_seen_ids:
                        counters["rows_duplicate"] += 1
                        continue
                    batch_seen_ids.add(normalized_id)
                    accepted_rows.append(
                        (
                            normalized_id,
                            raw_record.get("transaction_type"),
                            raw_record.get("sender"),
                            raw_record.get("receiver"),
                            amount,
                            fee,
                            str(raw_record["currency"]).upper(),
                            str(raw_record["transaction_status"]).lower(),
                            timestamp,
                            raw_record["source_system"],
                            datetime.now(UTC).replace(tzinfo=None),
                            path.name,
                            json.dumps(raw_record, default=str),
                        )
                    )

                if rejected_rows:
                    connection.executemany(
                        """INSERT INTO bronze.rejected_transactions
                           (rejection_id, source_filename, pipeline_run_id,
                            rejection_reason, rejection_timestamp, raw_source_payload)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        rejected_rows,
                    )

                if accepted_rows:
                    incoming_ids = pd.DataFrame(
                        {"transaction_id": [row[0] for row in accepted_rows]}
                    )
                    connection.register("_incoming_transaction_ids", incoming_ids)
                    existing_ids = {
                        str(row[0])
                        for row in connection.execute(
                            """SELECT DISTINCT CAST(incoming.transaction_id AS VARCHAR)
                               FROM _incoming_transaction_ids incoming
                               INNER JOIN bronze.transactions existing
                                 ON CAST(existing.transaction_id AS VARCHAR)
                                  = CAST(incoming.transaction_id AS VARCHAR)"""
                        ).fetchall()
                    }
                    connection.unregister("_incoming_transaction_ids")

                    unique_rows = [
                        row for row in accepted_rows if row[0] not in existing_ids
                    ]
                    counters["rows_duplicate"] += len(accepted_rows) - len(unique_rows)
                    if unique_rows:
                        connection.executemany(
                            """INSERT INTO bronze.transactions
                               (transaction_id, transaction_type, sender, receiver, amount, fee,
                                currency, transaction_status, transaction_timestamp, source_system,
                                ingestion_timestamp, source_filename, raw_source_payload)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            unique_rows,
                        )
                        counters["rows_ingested"] += len(unique_rows)

            connection.execute(
                """UPDATE bronze.ingestion_runs
                   SET rows_discovered=?, rows_ingested=?, rows_rejected=?, rows_duplicate=?,
                       completed_at=?, status='completed'
                   WHERE run_id=?""",
                [
                    counters["rows_discovered"],
                    counters["rows_ingested"],
                    counters["rows_rejected"],
                    counters["rows_duplicate"],
                    datetime.now(UTC).replace(tzinfo=None),
                    run_id,
                ],
            )
        except Exception:
            connection.execute(
                """UPDATE bronze.ingestion_runs
                   SET rows_discovered=?, rows_ingested=?, rows_rejected=?, rows_duplicate=?,
                       completed_at=?, status='failed'
                   WHERE run_id=?""",
                [
                    counters["rows_discovered"],
                    counters["rows_ingested"],
                    counters["rows_rejected"],
                    counters["rows_duplicate"],
                    datetime.now(UTC).replace(tzinfo=None),
                    run_id,
                ],
            )
            raise

    record_quality_check(
        warehouse.db_path,
        dataset_name=path.name,
        check_name="ingestion_record_validity",
        dimension="validity",
        records_evaluated=counters["rows_discovered"],
        records_failed=counters["rows_rejected"],
        pipeline_run_id=run_id,
        boundary="ingestion",
    )

    processed_path = DATA_PROCESSED_DIR / path.name
    if path.resolve() != processed_path.resolve():
        shutil.copy2(path, processed_path)
    logger.info("ingestion completed", extra={"run_id": run_id})
    return {"run_id": run_id, "source_filename": path.name, **counters}
