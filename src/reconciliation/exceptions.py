from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from src.warehouse.database import Warehouse

EXCEPTION_STATUSES = {"open", "investigating", "resolved"}
ALLOWED_TRANSITIONS = {
    "open": {"investigating", "resolved"},
    "investigating": {"open", "resolved"},
    "resolved": {"investigating"},
}
EXCEPTION_SEVERITIES = {
    "amount_mismatch": "high",
    "currency_mismatch": "high",
    "reversal_mismatch": "high",
    "unmatched_source_a": "medium",
    "unmatched_source_b": "medium",
    "ambiguous_match": "medium",
}


def severity_for_outcome(outcome: str) -> str:
    return EXCEPTION_SEVERITIES.get(outcome, "medium")


def transition_exception(
    db_path: Path | str,
    exception_id: str,
    new_status: str,
    *,
    changed_by: str,
    notes: str,
) -> dict[str, str]:
    status = new_status.strip().lower()
    actor = changed_by.strip()
    change_notes = notes.strip()
    if status not in EXCEPTION_STATUSES:
        raise ValueError(f"Unsupported reconciliation exception status: {new_status}")
    if not actor:
        raise ValueError("changed_by must not be empty")
    if not change_notes:
        raise ValueError("notes must not be empty")

    warehouse = Warehouse(db_path)
    warehouse.initialize()
    with warehouse.connect() as connection:
        row = connection.execute(
            """SELECT status FROM audit.reconciliation_exceptions
               WHERE exception_id=?""",
            [exception_id],
        ).fetchone()
        if row is None:
            raise KeyError(f"Reconciliation exception not found: {exception_id}")
        previous_status = str(row[0]).lower()
        if status not in ALLOWED_TRANSITIONS.get(previous_status, set()):
            raise ValueError(
                f"Cannot transition reconciliation exception from "
                f"{previous_status} to {status}"
            )

        changed_at = datetime.now(UTC).replace(tzinfo=None)
        resolved_at = changed_at if status == "resolved" else None
        resolution_notes = change_notes if status == "resolved" else None
        connection.execute(
            """UPDATE audit.reconciliation_exceptions
               SET status=?, resolved_at=?, resolution_notes=?
               WHERE exception_id=?""",
            [status, resolved_at, resolution_notes, exception_id],
        )
        connection.execute(
            """INSERT INTO audit.reconciliation_exception_events
               (event_id, exception_id, previous_status, new_status,
                changed_by, notes, changed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [
                str(uuid4()),
                exception_id,
                previous_status,
                status,
                actor,
                change_notes,
                changed_at,
            ],
        )
    return {
        "exception_id": exception_id,
        "previous_status": previous_status,
        "status": status,
    }
