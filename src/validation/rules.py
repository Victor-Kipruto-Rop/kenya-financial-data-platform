from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation


VALID_STATUSES = {"completed", "failed", "reversed", "pending"}


def validate_record(record: dict) -> tuple[bool, list[str]]:
    failures: list[str] = []
    transaction_id = record.get("transaction_id")
    if not transaction_id or str(transaction_id).strip() == "":
        failures.append("missing transaction_id")

    amount = record.get("amount")
    try:
        amount_decimal = Decimal(str(amount))
        if amount_decimal <= 0:
            failures.append("amount must be positive")
    except (InvalidOperation, TypeError, ValueError):
        failures.append("invalid amount")

    fee = record.get("fee")
    try:
        fee_decimal = Decimal(str(fee))
        if fee_decimal < 0:
            failures.append("fee must not be negative")
    except (InvalidOperation, TypeError, ValueError):
        failures.append("invalid fee")

    if not record.get("currency"):
        failures.append("missing currency")

    status = str(record.get("transaction_status") or "").lower()
    if status not in VALID_STATUSES:
        failures.append("invalid transaction status")

    timestamp = record.get("transaction_timestamp")
    try:
        if isinstance(timestamp, datetime):
            datetime_value = timestamp
        else:
            datetime_value = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
        if datetime_value.year < 1900:
            failures.append("invalid timestamp")
    except (TypeError, ValueError):
        failures.append("invalid timestamp")

    if not record.get("source_system"):
        failures.append("missing source_system")
    return not failures, failures
