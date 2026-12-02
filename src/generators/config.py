from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from src.common.config import FAKER_SEED


@dataclass(frozen=True)
class GeneratorConfig:
    target_transactions: int = 1000
    batch_size: int = 50_000
    seed: int = FAKER_SEED
    profile: str = "realistic"
    include_anomalies: bool = True
    anomaly_rate: float = 0.03
    output_directory: Path = Path("data/raw/generated")
    formats: tuple[str, ...] = ("parquet",)
    compression: str = "zstd"
    customers: bool = True
    merchants: bool = True
    mpesa: bool = True
    bank: bool = True
    merchant_payments: bool = True
    reversals: bool = True
    settlements: bool = True
    exceptions: bool = True
    monitor_memory: bool = True
    report_interval: int = 10_000
    max_memory_mb: int | None = None

    def __post_init__(self) -> None:
        if self.target_transactions < 0:
            raise ValueError("target_transactions must be zero or greater")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")
        if not 0 <= self.anomaly_rate <= 1:
            raise ValueError("anomaly_rate must be between 0 and 1")
        if self.profile not in {"clean", "realistic", "anomaly"}:
            raise ValueError("profile must be clean, realistic, or anomaly")
        invalid = set(self.formats) - {"csv", "json", "jsonl", "parquet"}
        if invalid:
            raise ValueError(f"unsupported formats: {sorted(invalid)}")


def format_tuple(value: str | Iterable[str]) -> tuple[str, ...]:
    if isinstance(value, str):
        value = value.split(",")
    return tuple(part.strip().lower() for part in value if part.strip())
