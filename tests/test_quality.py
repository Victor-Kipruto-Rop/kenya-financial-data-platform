import json
from datetime import UTC, datetime, timedelta

import pytest

from scripts.quality_scorecard import main as scorecard_main
from src.validation.pandera_adapter import validate_with_pandera
from src.validation.quality import record_quality_check
from src.validation.report import build_quality_scorecard, write_quality_scorecard
from src.warehouse.database import Warehouse
from src.warehouse.transform import QualityGateError, refresh_gold


def test_quality_check_persists_history(tmp_path):
    db_path = tmp_path / "quality.duckdb"
    result = record_quality_check(
        db_path,
        dataset_name="transactions",
        check_name="completeness",
        dimension="completeness",
        records_evaluated=100,
        records_failed=2,
        threshold=0.95,
        boundary="bronze_to_silver",
    )

    assert result["passed"] is True
    with Warehouse(db_path).connect() as connection:
        row = connection.execute(
            "SELECT records_evaluated, records_failed, passed "
            "FROM audit.data_quality_results"
        ).fetchone()
    assert row == (100, 2, True)


def test_quality_check_can_fail_threshold(tmp_path):
    db_path = tmp_path / "quality.duckdb"
    result = record_quality_check(
        db_path,
        dataset_name="transactions",
        check_name="validity",
        dimension="validity",
        records_evaluated=10,
        records_failed=4,
        threshold=0.90,
    )

    assert result["passed"] is False


def test_gold_publication_is_blocked_by_invalid_silver_rows(tmp_path):
    db_path = tmp_path / "gate.duckdb"
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO bronze.transactions
               (transaction_id, transaction_type, sender, receiver, amount, fee,
                currency, transaction_status, transaction_timestamp, source_system)
               VALUES ('TX-INVALID', 'test', 'sender', 'receiver', -1.00, 0.00,
                       'KES', 'completed', TIMESTAMP '2025-01-01 12:00:00', 'test')"""
        )

    with pytest.raises(QualityGateError, match="Gold publication was blocked"):
        refresh_gold(db_path)

    with warehouse.connect() as connection:
        fact_count = connection.execute(
            "SELECT COUNT(*) FROM gold.fact_transactions"
        ).fetchone()[0]
    assert fact_count == 0


def test_optional_pandera_adapter_validates_contract():
    valid, failures = validate_with_pandera([
        {
            "transaction_id": "TX-PANDERA",
            "amount": 100.0,
            "fee": 1.0,
            "currency": "KES",
            "transaction_status": "completed",
            "source_system": "test",
        }
    ])
    assert len(valid) == 1
    assert failures == []


def test_quality_scorecard_reports_observed_dimensions_and_freshness(tmp_path):
    db_path = tmp_path / "scorecard.duckdb"
    for dimension, failed in (
        ("completeness", 2),
        ("validity", 1),
        ("accuracy_proxy", 0),
        ("unregistered_dimension", 0),
    ):
        record_quality_check(
            db_path,
            dataset_name="source.csv",
            check_name=f"{dimension}_check",
            dimension=dimension,
            records_evaluated=10,
            records_failed=failed,
        )

    warehouse = Warehouse(db_path)
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO bronze.transactions
               (transaction_id, source_filename, ingestion_timestamp)
               VALUES (?, ?, ?)""",
            [
                "TX-SCORECARD",
                "source.csv",
                datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=30),
            ],
        )

    scorecard = build_quality_scorecard(
        db_path,
        dataset_name="source.csv",
        freshness_sla_hours=24,
    )

    assert scorecard["dimensions"]["completeness"]["score"] == 80
    assert scorecard["dimensions"]["validity"]["score"] == 90
    assert scorecard["dimensions"]["accuracy_proxy"]["score"] == 100
    assert scorecard["dimensions"]["uniqueness"]["score"] is None
    assert scorecard["dimensions"]["freshness"]["score"] == 0
    assert scorecard["overall_score"] == 67.5
    assert scorecard["scored_dimensions"] == 4
    assert "do not establish the real-world accuracy" in scorecard["accuracy_note"]


def test_quality_scorecard_missing_evidence_and_invalid_sla(tmp_path):
    db_path = tmp_path / "empty-scorecard.duckdb"
    scorecard = build_quality_scorecard(db_path)
    assert scorecard["overall_score"] is None
    assert scorecard["dimension_coverage_pct"] == 0
    assert scorecard["dimensions"]["freshness"]["score"] is None

    with pytest.raises(ValueError, match="freshness_sla_hours"):
        build_quality_scorecard(db_path, freshness_sla_hours=0)
    with pytest.raises(ValueError, match="freshness_sla_hours"):
        build_quality_scorecard(db_path, freshness_sla_hours=float("nan"))


def test_quality_scorecard_marks_freshness_and_zero_row_check(tmp_path):
    db_path = tmp_path / "fresh-scorecard.duckdb"
    record_quality_check(
        db_path,
        dataset_name="fresh.csv",
        check_name="completeness",
        dimension="completeness",
        records_evaluated=0,
        records_failed=0,
    )
    warehouse = Warehouse(db_path)
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO bronze.transactions
               (transaction_id, source_filename, ingestion_timestamp)
               VALUES (?, ?, ?)""",
            ["TX-FRESH", "fresh.csv", datetime.now(UTC).replace(tzinfo=None)],
        )

    scorecard = build_quality_scorecard(db_path, dataset_name="fresh.csv")

    assert scorecard["dimensions"]["completeness"]["score"] is None
    assert scorecard["dimensions"]["freshness"]["score"] == 100
    assert scorecard["overall_score"] == 100


def test_quality_scorecard_can_be_written_as_json(tmp_path):
    db_path = tmp_path / "scorecard.duckdb"
    output_path = tmp_path / "reports" / "quality.json"

    written = write_quality_scorecard(db_path, output_path)

    assert json.loads(output_path.read_text()) == written


def test_quality_scorecard_cli_writes_requested_report(tmp_path, capsys):
    output_path = tmp_path / "reports" / "scorecard.json"
    result = scorecard_main(
        [
            "--db-path",
            str(tmp_path / "cli.duckdb"),
            "--output",
            str(output_path),
        ]
    )

    assert result == 0
    assert json.loads(output_path.read_text())["overall_score"] is None
    assert str(output_path) in capsys.readouterr().out


def test_quality_scorecard_cli_prints_when_output_is_not_requested(tmp_path, capsys):
    result = scorecard_main(["--db-path", str(tmp_path / "stdout.duckdb")])

    assert result == 0
    assert json.loads(capsys.readouterr().out)["overall_score"] is None


@pytest.mark.parametrize(
    ("records_evaluated", "records_failed", "threshold"),
    [(-1, 0, 1), (2, -1, 1), (2, 3, 1), (2, 0, 1.1), (2, 0, float("nan"))],
)
def test_quality_check_rejects_invalid_counts_and_thresholds(
    tmp_path, records_evaluated, records_failed, threshold
):
    with pytest.raises(ValueError):
        record_quality_check(
            tmp_path / "invalid.duckdb",
            dataset_name="transactions",
            check_name="validity",
            dimension="validity",
            records_evaluated=records_evaluated,
            records_failed=records_failed,
            threshold=threshold,
        )


def test_quality_check_rejects_empty_dimension(tmp_path):
    with pytest.raises(ValueError, match="must not be empty"):
        record_quality_check(
            tmp_path / "invalid.duckdb",
            dataset_name="transactions",
            check_name="validity",
            dimension=" ",
            records_evaluated=1,
            records_failed=0,
        )
