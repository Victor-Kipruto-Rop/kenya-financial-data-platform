import pytest

from src.validation.rules import validate_record


def valid_record():
    return {
        "transaction_id": "SYN-1",
        "amount": "125.50",
        "fee": "2.00",
        "currency": "KES",
        "transaction_status": "completed",
        "transaction_timestamp": "2025-01-01T12:00:00",
        "source_system": "M-Pesa-Simulator",
    }


def test_valid_record_passes():
    assert validate_record(valid_record())[0]


def test_negative_amount_fails():
    record = valid_record()
    record["amount"] = "-1"
    valid, failures = validate_record(record)
    assert not valid
    assert "amount must be positive" in failures


def test_bad_timestamp_fails():
    record = valid_record()
    record["transaction_timestamp"] = "not-a-time"
    assert not validate_record(record)[0]


@pytest.mark.parametrize(
    ("field", "value", "expected_failure"),
    [
        ("amount", "1.001", "amount must use at most two decimal places"),
        ("fee", "0.001", "fee must use at most two decimal places"),
        ("currency", "US1", "invalid currency"),
    ],
)
def test_financial_precision_and_currency_format_are_enforced(
    field, value, expected_failure
):
    record = valid_record()
    record[field] = value

    valid, failures = validate_record(record)

    assert not valid
    assert expected_failure in failures
