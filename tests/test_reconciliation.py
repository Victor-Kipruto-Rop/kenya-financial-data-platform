import json
import subprocess
import sys
from decimal import Decimal

from src.reconciliation.engine import ReconciliationEngine
from src.warehouse.database import Warehouse


def test_reconciliation_exact_match(tmp_path):
    db_path = tmp_path / "reconciliation.duckdb"
    source_a = [
        {
            "transaction_id": "TX-1",
            "amount": Decimal("100.00"),
            "currency": "KES",
            "transaction_timestamp": "2025-01-01T10:00:00",
        }
    ]
    source_b = [
        {
            "transaction_id": "TX-1",
            "amount": Decimal("100.00"),
            "currency": "KES",
            "transaction_timestamp": "2025-01-01T10:01:00",
        }
    ]
    report = ReconciliationEngine(db_path).reconcile(source_a, source_b)

    assert report["counts"]["matched"] == 1
    with Warehouse(db_path).connect() as connection:
        result = connection.execute(
            "SELECT outcome, matching_strategy FROM audit.reconciliation_results"
        ).fetchone()
    assert result == ("matched", "exact_transaction_reference")


def test_reconciliation_amount_mismatch(tmp_path):
    db_path = tmp_path / "reconciliation.duckdb"
    source_a = [{"transaction_id": "TX-2", "amount": "100.00", "currency": "KES"}]
    source_b = [{"transaction_id": "TX-2", "amount": "90.00", "currency": "KES"}]

    report = ReconciliationEngine(db_path).reconcile(source_a, source_b)

    assert report["counts"]["amount_mismatch"] == 1


def test_reconciliation_source_specific_reference_and_reversal(tmp_path):
    db_path = tmp_path / "reconciliation.duckdb"
    source_a = [
        {
            "transaction_id": "TX-REV",
            "original_transaction_reference": "TXF-EXT-1",
            "amount": "100.00",
            "currency": "KES",
            "transaction_status": "completed",
        }
    ]
    source_b = [
        {
            "transaction_id": "BANK-ROW",
            "bank_reference": "TXF-EXT-1",
            "amount": "100.00",
            "currency": "KES",
            "transaction_status": "reversed",
        }
    ]

    report = ReconciliationEngine(db_path).reconcile(source_a, source_b)

    assert report["counts"]["reversal_mismatch"] == 1


def test_reconciliation_ambiguous_reference(tmp_path):
    db_path = tmp_path / "reconciliation.duckdb"
    source_a = [{"transaction_id": "TX-3", "amount": "100", "currency": "KES"}]
    source_b = [
        {"transaction_id": "TX-3", "amount": "100", "currency": "KES"},
        {"transaction_id": "TX-3", "amount": "100", "currency": "KES"},
    ]

    report = ReconciliationEngine(db_path).reconcile(source_a, source_b)

    assert report["counts"]["ambiguous_match"] == 1
    assert report["counts"]["matched"] == 0


def test_reconciliation_time_window(tmp_path):
    db_path = tmp_path / "reconciliation.duckdb"
    source_a = [
        {
            "transaction_id": "A",
            "amount": "50",
            "currency": "KES",
            "transaction_timestamp": "2025-01-01T12:00:00",
        }
    ]
    source_b = [
        {
            "transaction_id": "B",
            "amount": "50",
            "currency": "KES",
            "transaction_timestamp": "2025-01-01T12:02:00",
        }
    ]

    report = ReconciliationEngine(db_path).reconcile(
        source_a,
        source_b,
        time_window_seconds=300,
    )

    assert report["counts"]["matched"] == 1


def test_reconciliation_cli_accepts_independent_json(tmp_path):
    db_path = tmp_path / "reconciliation.duckdb"
    source_b = tmp_path / "independent.json"
    source_b.write_text(
        json.dumps(
            [
                {
                    "transaction_id": "TX-CLI",
                    "amount": 25.00,
                    "currency": "KES",
                    "transaction_timestamp": "2025-01-01T12:00:00",
                }
            ]
        )
    )
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        connection.execute(
            """INSERT INTO silver.transactions
               (transaction_id, transaction_type, sender, receiver, amount, fee,
                currency, transaction_status, transaction_timestamp, source_system,
                ingestion_timestamp, source_filename, raw_source_payload,
                is_duplicate, validation_status)
               VALUES (?, 'test', 'sender', 'receiver', 25.00, 0.00, 'KES',
                       'completed', TIMESTAMP '2025-01-01 12:00:00', 'test',
                       TIMESTAMP '2025-01-01 12:00:00', 'independent.json', '{}',
                       FALSE, 'valid')""",
            ["TX-CLI"],
        )

    completed = subprocess.run(
        [
            sys.executable,
            "scripts/reconcile.py",
            "--db-path",
            str(db_path),
            "--source-b-file",
            str(source_b),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
