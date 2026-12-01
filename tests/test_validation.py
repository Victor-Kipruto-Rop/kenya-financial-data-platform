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
