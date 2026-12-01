from src.validation.quality import record_quality_check
from src.validation.pandera_adapter import validate_with_pandera
from src.warehouse.database import Warehouse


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
