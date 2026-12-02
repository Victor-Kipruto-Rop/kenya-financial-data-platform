import json
import math
from datetime import UTC, datetime
from pathlib import Path

from src.warehouse.database import Warehouse

QUALITY_DIMENSIONS = (
    "completeness",
    "validity",
    "uniqueness",
    "consistency",
    "accuracy_proxy",
    "freshness",
)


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


def build_quality_scorecard(
    db_path: Path | str,
    *,
    dataset_name: str | None = None,
    freshness_sla_hours: float = 24,
) -> dict:
    if not math.isfinite(freshness_sla_hours) or freshness_sla_hours <= 0:
        raise ValueError("freshness_sla_hours must be a positive finite number")

    warehouse = Warehouse(db_path)
    warehouse.initialize()
    dataset_filter = "WHERE dataset_name = ?" if dataset_name is not None else ""
    filter_params = [dataset_name] if dataset_name is not None else []
    with warehouse.connect() as connection:
        quality_rows = connection.execute(
            f"""WITH latest_checks AS (
                    SELECT dataset_name, check_name, dimension, records_evaluated,
                           records_failed, evaluated_at,
                           ROW_NUMBER() OVER (
                               PARTITION BY dataset_name, check_name, dimension
                               ORDER BY evaluated_at DESC, quality_run_id DESC
                           ) AS row_number
                    FROM audit.data_quality_results
                    {dataset_filter}
                )
                SELECT dimension, SUM(records_evaluated), SUM(records_failed),
                       MAX(evaluated_at)
                FROM latest_checks
                WHERE row_number = 1
                GROUP BY dimension""",
            filter_params,
        ).fetchall()
        if dataset_name is None:
            latest_ingestion = connection.execute(
                "SELECT MAX(ingestion_timestamp) FROM bronze.transactions"
            ).fetchone()[0]
        else:
            latest_ingestion = connection.execute(
                "SELECT MAX(ingestion_timestamp) FROM bronze.transactions "
                "WHERE source_filename = ?",
                [dataset_name],
            ).fetchone()[0]

    dimensions = {
        dimension: {
            "score": None,
            "records_evaluated": 0,
            "records_failed": 0,
            "last_evaluated_at": None,
        }
        for dimension in QUALITY_DIMENSIONS
        if dimension != "freshness"
    }
    for dimension, evaluated, failed, last_evaluated in quality_rows:
        normalized_dimension = str(dimension or "").strip().lower()
        if normalized_dimension not in dimensions:
            continue
        evaluated_count = int(evaluated or 0)
        failed_count = int(failed or 0)
        score = (
            round((evaluated_count - failed_count) / evaluated_count * 100, 2)
            if evaluated_count
            else None
        )
        dimensions[normalized_dimension] = {
            "score": score,
            "records_evaluated": evaluated_count,
            "records_failed": failed_count,
            "last_evaluated_at": last_evaluated.isoformat() if last_evaluated else None,
        }

    freshness_score = None
    age_hours = None
    latest_ingestion_at = None
    if latest_ingestion is not None:
        now = datetime.now(UTC).replace(tzinfo=None)
        age_hours = max(0.0, (now - latest_ingestion).total_seconds() / 3600)
        freshness_score = 100.0 if age_hours <= freshness_sla_hours else 0.0
        latest_ingestion_at = latest_ingestion.isoformat()
    dimensions["freshness"] = {
        "score": freshness_score,
        "age_hours": round(age_hours, 2) if age_hours is not None else None,
        "sla_hours": freshness_sla_hours,
        "last_ingested_at": latest_ingestion_at,
    }

    available_scores = [
        item["score"] for item in dimensions.values() if item["score"] is not None
    ]
    return {
        "dataset_name": dataset_name,
        "overall_score": round(sum(available_scores) / len(available_scores), 2)
        if available_scores
        else None,
        "scored_dimensions": len(available_scores),
        "dimension_coverage_pct": round(
            len(available_scores) / len(QUALITY_DIMENSIONS) * 100, 2
        ),
        "dimensions": dimensions,
        "accuracy_note": (
            "Accuracy proxy checks validate synthetic-data and processing behavior; "
            "they do not establish the real-world accuracy of financial records."
        ),
    }


def write_quality_scorecard(
    db_path: Path | str,
    output_path: Path,
    *,
    dataset_name: str | None = None,
    freshness_sla_hours: float = 24,
) -> dict:
    scorecard = build_quality_scorecard(
        db_path,
        dataset_name=dataset_name,
        freshness_sla_hours=freshness_sla_hours,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(scorecard, indent=2), encoding="utf-8")
    return scorecard
