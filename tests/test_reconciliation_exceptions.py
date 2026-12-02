import pytest

from src.reconciliation import ReconciliationEngine, transition_exception
from src.warehouse.database import Warehouse


def test_reconciliation_exception_is_persisted_and_lifecycle_is_audited(tmp_path):
    db_path = tmp_path / "exception_workflow.duckdb"
    report = ReconciliationEngine(db_path).reconcile(
        [{"transaction_id": "TX-1", "amount": "100", "currency": "KES"}],
        [{"transaction_id": "TX-1", "amount": "90", "currency": "KES"}],
    )
    assert report["counts"]["exceptions"] == 1

    warehouse = Warehouse(db_path)
    with warehouse.connect() as connection:
        exception_id, exception_type, status, severity = connection.execute(
            """SELECT exception_id, exception_type, status, severity
               FROM audit.reconciliation_exceptions"""
        ).fetchone()
        initial_event_count = connection.execute(
            """SELECT COUNT(*) FROM audit.reconciliation_exception_events
               WHERE exception_id=?""",
            [exception_id],
        ).fetchone()[0]
    assert (exception_type, status, severity) == ("amount_mismatch", "open", "high")
    assert initial_event_count == 1

    first_transition = transition_exception(
        db_path,
        exception_id,
        "investigating",
        changed_by="analyst-1",
        notes="Checking the bank posting",
    )
    resolved_transition = transition_exception(
        db_path,
        exception_id,
        "resolved",
        changed_by="analyst-1",
        notes="Confirmed a delayed fee correction",
    )
    reopened_transition = transition_exception(
        db_path,
        exception_id,
        "investigating",
        changed_by="analyst-2",
        notes="Reopened after new source evidence",
    )

    assert first_transition["previous_status"] == "open"
    assert resolved_transition["status"] == "resolved"
    assert reopened_transition["previous_status"] == "resolved"
    with warehouse.connect() as connection:
        status, resolved_at, resolution_notes, event_count = connection.execute(
            """SELECT exception.status, exception.resolved_at,
                      exception.resolution_notes,
                      (SELECT COUNT(*) FROM audit.reconciliation_exception_events
                       WHERE exception_id=exception.exception_id)
               FROM audit.reconciliation_exceptions AS exception
               WHERE exception_id=?""",
            [exception_id],
        ).fetchone()
        event_history = connection.execute(
            """SELECT previous_status, new_status, changed_by
               FROM audit.reconciliation_exception_events
               WHERE exception_id=? ORDER BY changed_at, event_id""",
            [exception_id],
        ).fetchall()
    assert (status, resolved_at, resolution_notes, event_count) == (
        "investigating",
        None,
        None,
        4,
    )
    assert [event[:2] for event in event_history] == [
        (None, "open"),
        ("open", "investigating"),
        ("investigating", "resolved"),
        ("resolved", "investigating"),
    ]


def test_exception_lifecycle_rejects_invalid_transitions_and_inputs(tmp_path):
    db_path = tmp_path / "exception_workflow.duckdb"
    report = ReconciliationEngine(db_path).reconcile(
        [{"transaction_id": "TX-1", "amount": "100", "currency": "KES"}],
        [],
    )
    with Warehouse(db_path).connect() as connection:
        exception_id = connection.execute(
            "SELECT exception_id FROM audit.reconciliation_exceptions"
        ).fetchone()[0]

    with pytest.raises(ValueError, match="Unsupported"):
        transition_exception(
            db_path, exception_id, "closed", changed_by="analyst", notes="Done"
        )
    with pytest.raises(ValueError, match="changed_by"):
        transition_exception(
            db_path, exception_id, "investigating", changed_by=" ", notes="Review"
        )
    with pytest.raises(ValueError, match="notes"):
        transition_exception(
            db_path, exception_id, "investigating", changed_by="analyst", notes=" "
        )
    with pytest.raises(ValueError, match="Cannot transition"):
        transition_exception(
            db_path,
            exception_id,
            "open",
            changed_by="analyst",
            notes="No transition from open to open",
        )
    with pytest.raises(KeyError, match="not found"):
        transition_exception(
            db_path,
            "missing-exception",
            "investigating",
            changed_by="analyst",
            notes="Check missing record",
        )
    assert report["counts"]["exceptions"] == 1
