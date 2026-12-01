from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class SourceContract:
    name: str
    version: str
    required_fields: tuple[str, ...]
    allowed_statuses: frozenset[str] = frozenset({"completed", "failed", "reversed", "pending"})
    allowed_currencies: frozenset[str] = frozenset({"KES", "USD"})
    positive_amount_fields: tuple[str, ...] = ("amount",)
    non_negative_fields: tuple[str, ...] = ("fee",)
    unique_fields: tuple[str, ...] = ("transaction_id",)


SYNTHETIC_TRANSACTIONS_V1 = SourceContract(
    name="synthetic_transactions",
    version="1.0",
    required_fields=(
        "transaction_id",
        "transaction_type",
        "sender",
        "receiver",
        "amount",
        "fee",
        "currency",
        "transaction_status",
        "transaction_timestamp",
        "source_system",
    ),
)
