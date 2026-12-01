from __future__ import annotations

from datetime import datetime, timedelta
import json
import random
import uuid
from pathlib import Path
from typing import Iterator

from faker import Faker
import pandas as pd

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
        amount = round(rng.uniform(10, 250000), 2)
        fee = round(amount * rng.uniform(0.001, 0.015), 2)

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

    if count >= 2:
        records[-1] = dict(records[-2])
        records[-1]["receiver"] = records[-1].get("receiver")

    return records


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
    records = generate_transactions(count, seed, start_date, end_date, anomaly_rate)
    stem = f"synthetic_transactions_seed_{seed}"
    frame = pd.DataFrame(records)
    outputs: dict[str, Path] = {}

    if "csv" in formats:
        path = output_dir / f"{stem}.csv"
        frame.to_csv(path, index=False)
        outputs["csv"] = path
    if "json" in formats:
        path = output_dir / f"{stem}.json"
        with path.open("w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2)
        outputs["json"] = path
    if "jsonl" in formats:
        path = output_dir / f"{stem}.jsonl"
        with path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record) + "\n")
        outputs["jsonl"] = path
    if "parquet" in formats:
        path = output_dir / f"{stem}.parquet"
        frame.to_parquet(path, index=False)
        outputs["parquet"] = path
    return outputs
