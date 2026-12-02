from __future__ import annotations

import json
import random
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pandas as pd
from faker import Faker

TRANSACTION_TYPES = [
    ("Customer Deposit", 0.16),
    ("Withdrawal", 0.18),
    ("Customer to Business", 0.24),
    ("Send Money", 0.20),
    ("Merchant Payment", 0.14),
    ("Reversal", 0.08),
]
STATUSES = ["completed", "completed", "completed", "completed", "failed", "reversed"]
CURRENCIES = ["KES", "KES", "KES", "KES", "USD"]


def _weighted_choice(rng: random.Random, choices: list[tuple[str, float]]) -> str:
    roll = rng.random()
    cumulative = 0.0
    for value, weight in choices:
        cumulative += weight
        if roll <= cumulative:
            return value
    return choices[-1][0]


def generate_transactions(
    count: int = 1000,
    seed: int = 42,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    anomaly_rate: float = 0.05,
):
    rng = random.Random(seed)
    fake = Faker("en_KE")
    fake.seed_instance(seed)
    start_date = start_date or datetime(2025, 1, 1)
    end_date = end_date or datetime(2025, 1, 31, 23, 59, 59)
    span_seconds = max(1, int((end_date - start_date).total_seconds()))

    records = []
    for index in range(count):
        transaction_type = _weighted_choice(rng, TRANSACTION_TYPES)
        status = rng.choice(STATUSES)
        transaction_time = start_date + timedelta(seconds=rng.randint(0, span_seconds))
        amount = (Decimal(rng.randint(1000, 25000000)) / Decimal(100)).quantize(
            Decimal("0.01")
        )
        fee = (amount * Decimal(rng.randint(1, 15)) / Decimal(1000)).quantize(
            Decimal("0.01")
        )

        record = {
            "transaction_id": f"SYN-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}:{index}')}",
            "transaction_type": transaction_type,
            "sender": fake.phone_number() if transaction_type != "Customer Deposit" else "SYSTEM",
            "receiver": fake.phone_number(),
            "amount": amount,
            "fee": fee,
            "currency": rng.choice(CURRENCIES),
            "transaction_status": status,
            "transaction_timestamp": transaction_time.isoformat(),
            "source_system": rng.choice(["M-Pesa-Simulator", "Bank-CBS-Simulator", "Merchant-Simulator"]),
        }

        anomaly = rng.random()
        if anomaly < anomaly_rate:
            anomaly_type = rng.choice(["missing", "negative_amount", "bad_timestamp", "invalid_status"])
            if anomaly_type == "missing":
                record[rng.choice(["sender", "currency", "transaction_id"])] = None
            elif anomaly_type == "negative_amount":
                record["amount"] = -abs(record["amount"])
            elif anomaly_type == "bad_timestamp":
                record["transaction_timestamp"] = "not-a-timestamp"
            else:
                record["transaction_status"] = "unknown_status"
        records.append(record)

    return records


def generate_customers(count: int, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    fake = Faker("en_KE")
    fake.seed_instance(seed)
    counties = ["Nairobi", "Mombasa", "Kiambu", "Nakuru", "Kisumu", "Uasin Gishu"]
    return [{
        "customer_id": f"CUST-{rng.randrange(10**8, 10**9):09d}",
        "customer_reference": f"CUF{seed}{index:08d}",
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "customer_type": rng.choice(["individual", "individual", "individual", "business"]),
        "country_code": "KE",
        "county": rng.choice(counties),
        "sub_county": f"Sub-county-{rng.randint(1, 40):02d}",
        "registration_date": "2024-01-01",
        "account_status": rng.choice(["active", "active", "active", "suspended"]),
        "created_at": "2024-01-01T00:00:00",
    } for index in range(count)]


def generate_merchants(count: int, seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    categories = ["Retail", "Supermarket", "Restaurant", "Transport", "Fuel",
                  "Healthcare", "Education", "Hospitality", "E-commerce",
                  "Professional services"]
    counties = ["Nairobi", "Mombasa", "Kiambu", "Nakuru", "Kisumu", "Uasin Gishu"]
    return [{
        "merchant_id": f"MER-{rng.randrange(10**8, 10**9):09d}",
        "merchant_reference": f"MRF{seed}{index:08d}",
        "merchant_name": f"Synthetic Merchant {index:05d}",
        "merchant_category": rng.choice(categories),
        "business_type": rng.choice(["sole_proprietor", "partnership", "limited_company"]),
        "county": rng.choice(counties),
        "sub_county": f"SC-{rng.randint(1, 40):02d}",
        "registration_date": "2024-01-01",
        "settlement_account_reference": f"ACCT-{seed}-{index:08d}",
        "merchant_status": rng.choice(["active", "active", "active", "inactive"]),
        "created_at": "2024-01-01T00:00:00",
    } for index in range(count)]


def generate_reversals(transactions: list[dict], seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    result = []
    for index, transaction in enumerate(transactions):
        if transaction.get("transaction_status") == "reversed" or (
            transaction.get("transaction_status") == "SUCCESS" and rng.random() < 0.02
        ):
            amount = Decimal(str(transaction["amount"])).quantize(Decimal("0.01"))
            result.append({
                "reversal_id": f"REV-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}:reversal:{index}')}",
                "reversal_reference": f"RRF{seed}{index:08d}",
                "original_transaction_id": transaction["transaction_id"],
                "original_transaction_reference": transaction.get("transaction_reference", transaction["transaction_id"]),
                "reversal_amount": amount,
                "currency": transaction.get("currency", "KES"),
                "reversal_reason": rng.choice(["customer_request", "fraud_review", "duplicate", "technical_error"]),
                "reversal_status": "COMPLETED",
                "reversal_timestamp": transaction.get("transaction_timestamp", "2025-01-01T00:00:00"),
                "source_system": "Reversal-Simulator",
                "created_at": transaction.get("transaction_timestamp", "2025-01-01T00:00:00"),
            })
    return result


def generate_bank_transactions(transactions: list[dict], seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    banks = ["Synthetic Cooperative Bank", "Synthetic Kenya Bank", "Synthetic Equity Bank"]
    result = []
    for index, transaction in enumerate(transactions):
        if rng.random() >= 0.72:
            continue
        amount = Decimal(str(transaction["amount"])).quantize(Decimal("0.01"))
        if rng.random() < 0.01:
            amount -= Decimal("1.00")
        timestamp = str(transaction.get("transaction_timestamp", "2025-01-01T00:00:00"))
        result.append({
            "bank_transaction_id": f"BNK-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}:bank:{index}')}",
            "bank_reference": f"BKF{seed}{index:010d}",
            "original_transaction_reference": transaction.get("transaction_reference", transaction["transaction_id"]),
            "account_reference": f"AC-{seed}-{index:010d}",
            "customer_id": transaction.get("customer_id"),
            "merchant_id": transaction.get("merchant_id"),
            "transaction_type": transaction["transaction_type"],
            "amount": amount,
            "currency": transaction.get("currency", "KES"),
            "debit_credit_indicator": rng.choice(["DEBIT", "CREDIT"]),
            "transaction_status": transaction.get("transaction_status", "completed").upper(),
            "transaction_timestamp": timestamp,
            "posting_timestamp": timestamp,
            "bank_name": rng.choice(banks),
            "source_system": "Bank-CBS-Simulator",
            "created_at": timestamp,
        })
    return result


def generate_merchant_payments(transactions: list[dict], seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    result = []
    for index, transaction in enumerate(transactions):
        if transaction.get("merchant_id") is None or rng.random() >= 0.85:
            continue
        timestamp = str(transaction.get("transaction_timestamp", "2025-01-01T00:00:00"))
        status = "PAID" if str(transaction.get("transaction_status", "")).lower() in {"completed", "success"} else "UNPAID"
        result.append({
            "merchant_payment_id": f"MPY-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}:merchant:{index}')}",
            "merchant_reference": f"MRF{seed}{index:08d}",
            "transaction_reference": transaction.get("transaction_reference", transaction["transaction_id"]),
            "merchant_id": transaction["merchant_id"],
            "customer_id": transaction.get("customer_id"),
            "order_reference": f"ORD-{seed}-{index:010d}",
            "amount": Decimal(str(transaction["amount"])).quantize(Decimal("0.01")),
            "currency": transaction.get("currency", "KES"),
            "payment_method": rng.choice(["MOBILE_MONEY", "CARD", "BANK_TRANSFER"]),
            "payment_status": status,
            "payment_timestamp": timestamp,
            "settlement_status": "SETTLED" if status == "PAID" else "PENDING",
            "source_system": "Merchant-POS-Simulator",
            "created_at": timestamp,
        })
    return result


def generate_settlements(merchant_payments: list[dict], seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    result = []
    grouped: dict[str, list[dict]] = {}
    for payment in merchant_payments:
        if payment.get("settlement_status") == "SETTLED":
            grouped.setdefault(str(payment["merchant_id"]), []).append(payment)
    for merchant_index, (merchant_id, payments) in enumerate(grouped.items()):
        total = sum((Decimal(str(payment["amount"])) for payment in payments), Decimal("0.00"))
        timestamp = str(payments[0].get("payment_timestamp", "2025-01-01T00:00:00"))
        result.append({
            "settlement_id": f"STL-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}:settlement:{merchant_index}')}",
            "settlement_reference": f"SET{seed}{merchant_index:010d}",
            "merchant_id": merchant_id,
            "settlement_account_reference": f"ACCT-{seed}-{merchant_index:08d}",
            "settlement_amount": total.quantize(Decimal("0.01")),
            "currency": "KES",
            "settlement_date": timestamp[:10],
            "settlement_status": rng.choice(["COMPLETED", "COMPLETED", "PENDING"]),
            "source_system": "Settlement-Simulator",
            "created_at": timestamp,
        })
    return result


def generate_reconciliation_exceptions(
    transactions: list[dict],
    bank_transactions: list[dict] | None = None,
    merchant_payments: list[dict] | None = None,
    seed: int = 42,
) -> list[dict]:
    rng = random.Random(seed)
    exceptions = []
    for index, transaction in enumerate(transactions):
        if rng.random() >= 0.025:
            continue
        amount = Decimal(str(transaction["amount"])).quantize(Decimal("0.01"))
        exception_type = rng.choice([
            "MISSING_IN_SOURCE", "AMOUNT_MISMATCH", "DUPLICATE_TRANSACTION",
            "STATUS_MISMATCH", "TIMESTAMP_MISMATCH", "UNMATCHED_TRANSACTION",
            "REVERSAL_MISMATCH",
        ])
        observed = amount
        if exception_type in {"AMOUNT_MISMATCH", "REVERSAL_MISMATCH"}:
            observed = amount + Decimal("1.00")
        exceptions.append({
            "exception_id": f"EXC-{uuid.uuid5(uuid.NAMESPACE_DNS, f'{seed}:exception:{index}')}",
            "transaction_reference": transaction.get("transaction_reference", transaction["transaction_id"]),
            "source_a": "MOBILE_MONEY",
            "source_b": rng.choice(["BANK", "MERCHANT"]),
            "exception_type": exception_type,
            "expected_amount": amount,
            "observed_amount": observed,
            "amount_difference": (observed - amount).quantize(Decimal("0.01")),
            "exception_status": "OPEN",
            "detected_at": transaction.get("transaction_timestamp", "2025-01-01T00:00:00"),
        })
    return exceptions


def write_synthetic_dataset(
    output_dir: Path,
    count: int = 1000,
    seed: int = 42,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    anomaly_rate: float = 0.05,
    formats: tuple[str, ...] = ("csv",),
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = f"synthetic_transactions_seed_{seed}"
    outputs: dict[str, Path] = {}
    batch_size = 50_000
    handles: dict[str, object] = {}
    parquet_writer = None

    paths = {name: output_dir / f"{stem}.{name if name != 'json' else 'json'}" for name in formats}
    if "csv" in formats:
        paths["csv"] = output_dir / f"{stem}.csv"
    if "jsonl" in formats:
        paths["jsonl"] = output_dir / f"{stem}.jsonl"
    if "json" in formats:
        paths["json"] = output_dir / f"{stem}.json"
    if "parquet" in formats:
        paths["parquet"] = output_dir / f"{stem}.parquet"

    try:
        if "json" in formats:
            handles["json"] = paths["json"].open("w", encoding="utf-8")
            handles["json"].write("[")
        if "csv" in formats:
            handles["csv"] = paths["csv"].open("w", encoding="utf-8", newline="")
        if "jsonl" in formats:
            handles["jsonl"] = paths["jsonl"].open("w", encoding="utf-8")

        import pyarrow as pa
        import pyarrow.parquet as pq

        writer_open = False
        json_first = True

        for start in range(0, count, batch_size):
            batch_count = min(batch_size, count - start)
            records = generate_transactions(
                batch_count, seed + start, start_date, end_date, anomaly_rate
            )
            # The seed offset makes this batch reproducible but avoids duplicating the
            # first million-record object graph in memory.
            frame = pd.DataFrame(records)
            if "csv" in formats:
                frame.to_csv(handles["csv"], index=False, header=(start == 0))
            if "jsonl" in formats:
                for record in records:
                    handles["jsonl"].write(json.dumps(record, default=str) + "\n")
            if "json" in formats:
                for record in records:
                    if not json_first:
                        handles["json"].write(",")
                    handles["json"].write(json.dumps(record, default=str))
                    json_first = False
            if "parquet" in formats:
                table = pa.Table.from_pandas(frame, preserve_index=False)
                if not writer_open:
                    parquet_writer = pq.ParquetWriter(paths["parquet"], table.schema, compression="zstd")
                    writer_open = True
                parquet_writer.write_table(table)

        if "json" in formats:
            handles["json"].write("]")
    finally:
        if parquet_writer is not None:
            parquet_writer.close()
        for handle in handles.values():
            handle.close()

    for name in formats:
        if name in paths:
            outputs[name] = paths[name]
    return outputs
