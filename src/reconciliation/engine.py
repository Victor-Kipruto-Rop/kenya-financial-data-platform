from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from src.reconciliation.exceptions import severity_for_outcome
from src.warehouse.database import Warehouse


class ReconciliationEngine:
    def __init__(self, db_path: Path | str):
        self.db_path = db_path

    def reconcile(
        self,
        source_a: Iterable[Mapping],
        source_b: Iterable[Mapping],
        *,
        source_a_name: str = "source_a",
        source_b_name: str = "source_b",
        time_window_seconds: int = 300,
    ) -> dict:
        run_id = str(uuid4())
        a_records = list(source_a)
        b_records = list(source_b)
        unmatched_b = set(range(len(b_records)))
        outcomes: list[dict] = []

        for a_index, a in enumerate(a_records):
            candidates = [
                (b_index, b)
                for b_index, b in enumerate(b_records)
                if b_index in unmatched_b and self._exact_reference(a, b)
            ]
            if len(candidates) == 1:
                b_index, b = candidates[0]
                outcome = self._classify(a, b, "exact_transaction_reference")
                unmatched_b.discard(b_index)
            elif len(candidates) > 1:
                outcome = self._ambiguous(a)
            else:
                b_index = self._time_window_candidate(
                    a, b_records, unmatched_b, time_window_seconds
                )
                if b_index is None:
                    outcome = self._unmatched_source_a(a)
                else:
                    b = b_records[b_index]
                    outcome = self._classify(a, b, "time_window_composite")
                    unmatched_b.discard(b_index)
            outcome["source_a_id"] = str(a.get("transaction_id") or "")
            outcome["source_b_id"] = str(outcome.get("source_b_id") or "")
            outcomes.append(outcome)

        for b_index in sorted(unmatched_b):
            b = b_records[b_index]
            outcomes.append(
                {
                    "source_a_id": "",
                    "source_b_id": str(b.get("transaction_id") or ""),
                    "matching_strategy": "unmatched_source_b",
                    "match_confidence": Decimal(0),
                    "outcome": "unmatched_source_b",
                    "difference_amount": None,
                    "currency": b.get("currency"),
                    "explanation": "No source A transaction matched this source B record",
                }
            )

        counts = {
            "matched": sum(item["outcome"] == "matched" for item in outcomes),
            "unmatched_source_a": sum(
                item["outcome"] == "unmatched_source_a" for item in outcomes
            ),
            "unmatched_source_b": sum(
                item["outcome"] == "unmatched_source_b" for item in outcomes
            ),
            "amount_mismatch": sum(
                item["outcome"] == "amount_mismatch" for item in outcomes
            ),
            "currency_mismatch": sum(
                item["outcome"] == "currency_mismatch" for item in outcomes
            ),
            "reversal_mismatch": sum(
                item["outcome"] == "reversal_mismatch" for item in outcomes
            ),
            "ambiguous_match": sum(
                item["outcome"] == "ambiguous_match" for item in outcomes
            ),
            "exceptions": sum(item["outcome"] != "matched" for item in outcomes),
        }
        mismatch_count = (
            counts["amount_mismatch"]
            + counts["currency_mismatch"]
            + counts["reversal_mismatch"]
        )
        started = datetime.now(UTC).replace(tzinfo=None)
        warehouse = Warehouse(self.db_path)
        warehouse.initialize()
        with warehouse.connect() as connection:
            connection.execute(
                """INSERT INTO audit.reconciliation_runs
                   (reconciliation_run_id, source_a, source_b, strategy, status,
                    started_at, completed_at, matched_count, unmatched_source_a,
                    unmatched_source_b, mismatch_count, ambiguous_count)
                   VALUES (?, ?, ?, 'composite', 'completed', ?, ?, ?, ?, ?, ?, ?)""",
                [
                    run_id,
                    source_a_name,
                    source_b_name,
                    started,
                    datetime.now(UTC).replace(tzinfo=None),
                    counts["matched"],
                    counts["unmatched_source_a"],
                    counts["unmatched_source_b"],
                    mismatch_count,
                    counts["ambiguous_match"],
                ],
            )
            for item in outcomes:
                connection.execute(
                    """INSERT INTO audit.reconciliation_results
                       (reconciliation_run_id, source_a_id, source_b_id,
                        matching_strategy, match_confidence, outcome, difference_amount,
                        currency, processing_timestamp, explanation)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    [
                        run_id,
                        item["source_a_id"],
                        item["source_b_id"],
                        item["matching_strategy"],
                        item["match_confidence"],
                        item["outcome"],
                        item["difference_amount"],
                        item["currency"],
                        datetime.now(UTC).replace(tzinfo=None),
                        item["explanation"],
                    ],
                )
                if item["outcome"] != "matched":
                    exception_id = str(uuid4())
                    detected_at = datetime.now(UTC).replace(tzinfo=None)
                    connection.execute(
                        """INSERT INTO audit.reconciliation_exceptions
                           (exception_id, reconciliation_run_id, exception_type,
                            status, severity, source_a_id, source_b_id, detected_at)
                           VALUES (?, ?, ?, 'open', ?, ?, ?, ?)""",
                        [
                            exception_id,
                            run_id,
                            item["outcome"],
                            severity_for_outcome(item["outcome"]),
                            item["source_a_id"],
                            item["source_b_id"],
                            detected_at,
                        ],
                    )
                    connection.execute(
                        """INSERT INTO audit.reconciliation_exception_events
                           (event_id, exception_id, previous_status, new_status,
                            changed_by, notes, changed_at)
                           VALUES (?, ?, NULL, 'open', 'system', ?, ?)""",
                        [
                            str(uuid4()),
                            exception_id,
                            item["explanation"],
                            detected_at,
                        ],
                    )
        return {"reconciliation_run_id": run_id, "counts": counts}

    @staticmethod
    def _exact_reference(a: Mapping, b: Mapping) -> bool:
        reference_fields = (
            "transaction_id",
            "transaction_reference",
            "external_reference",
            "original_transaction_reference",
            "bank_reference",
            "merchant_reference",
        )
        for field in reference_fields:
            a_value = str(a.get(field) or "").strip()
            if not a_value:
                continue
            for b_field in reference_fields:
                b_value = str(b.get(b_field) or "").strip()
                if a_value and b_value and a_value == b_value:
                    return True
        return False

    @staticmethod
    def _timestamp(value) -> datetime | None:
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value))
        except (TypeError, ValueError):
            return None

    def _time_window_candidate(
        self,
        a: Mapping,
        b_records: list[Mapping],
        available: set[int],
        window_seconds: int,
    ) -> int | None:
        a_time = self._timestamp(a.get("transaction_timestamp"))
        if a_time is None:
            return None
        matches: list[tuple[int, Mapping]] = []
        for index in available:
            b = b_records[index]
            b_time = self._timestamp(b.get("transaction_timestamp"))
            if (
                b_time is not None
                and abs((b_time - a_time).total_seconds()) <= window_seconds
            ):
                matches.append((index, b))
        if len(matches) == 1:
            return matches[0][0]
        return None

    def _classify(self, a: Mapping, b: Mapping, strategy: str) -> dict:
        a_currency = str(a.get("currency") or "").upper()
        b_currency = str(b.get("currency") or "").upper()
        if a_currency and b_currency and a_currency != b_currency:
            return self._base_result(
                a, b, strategy, "currency_mismatch", Decimal(0), "Currency differs"
            )
        try:
            difference = Decimal(str(a.get("amount"))) - Decimal(str(b.get("amount")))
        except (ArithmeticError, TypeError, ValueError):
            return self._base_result(
                a, b, strategy, "amount_mismatch", None, "Amount could not be compared"
            )
        if difference != 0:
            return self._base_result(
                a,
                b,
                strategy,
                "amount_mismatch",
                difference,
                "Source amounts differ",
            )
        a_status = str(a.get("transaction_status") or "").lower()
        b_status = str(b.get("transaction_status") or "").lower()
        if ("reversed" in {a_status, b_status}) and a_status != b_status:
            return self._base_result(
                a,
                b,
                strategy,
                "reversal_mismatch",
                difference,
                "One source marks the transaction reversed while the other does not",
            )
        return self._base_result(
            a, b, strategy, "matched", difference, "Exact reference and amount matched"
        )

    @staticmethod
    def _base_result(
        a: Mapping,
        b: Mapping,
        strategy: str,
        outcome: str,
        difference: Decimal | None,
        explanation: str,
    ) -> dict:
        confidence = Decimal(1) if outcome == "matched" else Decimal("0.95")
        return {
            "source_a_id": str(a.get("transaction_id") or ""),
            "source_b_id": str(b.get("transaction_id") or ""),
            "matching_strategy": strategy,
            "match_confidence": confidence,
            "outcome": outcome,
            "difference_amount": difference,
            "currency": str(a.get("currency") or b.get("currency") or "").upper(),
            "explanation": explanation,
        }

    def _ambiguous(self, a: Mapping) -> dict:
        return {
            "source_a_id": str(a.get("transaction_id") or ""),
            "source_b_id": "",
            "matching_strategy": "exact_transaction_reference",
            "match_confidence": Decimal(0),
            "outcome": "ambiguous_match",
            "difference_amount": None,
            "currency": str(a.get("currency") or "").upper(),
            "explanation": "Multiple source B records matched the source A reference",
        }

    def _unmatched_source_a(self, a: Mapping) -> dict:
        return {
            "source_a_id": str(a.get("transaction_id") or ""),
            "source_b_id": "",
            "matching_strategy": "composite",
            "match_confidence": Decimal(0),
            "outcome": "unmatched_source_a",
            "difference_amount": None,
            "currency": str(a.get("currency") or "").upper(),
            "explanation": "No source B record matched this source A transaction",
        }
