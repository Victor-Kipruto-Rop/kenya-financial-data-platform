from __future__ import annotations

import json
import sys
import time
import tracemalloc
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from .config import GeneratorConfig
from .manifest import sha256_file, write_manifest
from .profiles import get_profile
from .synthetic_transactions import (
    generate_bank_transactions,
    generate_customers,
    generate_merchant_payments,
    generate_merchants,
    generate_reconciliation_exceptions,
    generate_reversals,
    generate_transactions,
)


class GenerationEngine:
    def __init__(self, config: GeneratorConfig):
        self.config = config

    def generate(self) -> dict:
        if self.config.profile == "clean":
            include_anomalies = False
            anomaly_rate = 0.0
        else:
            include_anomalies = self.config.include_anomalies
            anomaly_rate = get_profile(self.config.profile).anomaly_rate
            if self.config.anomaly_rate != 0.03:
                anomaly_rate = self.config.anomaly_rate

        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        run_id = f"{timestamp}_{self.config.seed}"
        run_dir = self.config.output_directory / f"run_id={run_id}"
        if run_dir.exists():
            suffix = 1
            while (base := run_dir.with_name(f"{run_dir.name}_{suffix}")).exists():
                suffix += 1
            run_dir = base
        run_dir.mkdir(parents=True)
        manifest_path = run_dir / "manifests" / "manifest.json"
        manifest_path.parent.mkdir(parents=True)

        manifest = {
            "run_id": run_id,
            "project_version": "0.1.0",
            "generation_timestamp": datetime.now(UTC).isoformat(),
            "random_seed": self.config.seed,
            "requested_transaction_count": self.config.target_transactions,
            "actual_transaction_count": 0,
            "batch_size": self.config.batch_size,
            "output_formats": list(self.config.formats),
            "compression": self.config.compression,
            "dataset_names": [],
            "row_counts": {},
            "file_names": [],
            "file_sizes": {},
            "checksums": {},
            "schema_versions": {"synthetic_transactions": "1.0"},
            "anomaly_counts": {},
            "start_time": time.time(),
            "end_time": None,
            "elapsed_seconds": None,
            "generation_throughput": None,
            "peak_memory_usage": 0,
            "generation_status": "RUNNING",
        }
        write_manifest(manifest_path, manifest)
        tracemalloc.start()
        started = time.perf_counter()
        row_counts = {}
        file_names = []
        try:
            customers = generate_customers(max(100, min(10_000, self.config.target_transactions // 10)), self.config.seed)
            merchants = generate_merchants(max(20, min(2_000, self.config.target_transactions // 50)), self.config.seed)

            canonical_path = run_dir / "mpesa"
            canonical_path.mkdir()
            writers = self._open_writers(canonical_path, "transactions")
            bank_path = run_dir / "bank"
            merchant_path = run_dir / "merchant_payments"
            exception_path = run_dir / "exceptions"
            bank_path.mkdir()
            merchant_path.mkdir()
            exception_path.mkdir()
            bank_writers = self._open_writers(bank_path, "bank_transactions")
            merchant_writers = self._open_writers(merchant_path, "merchant_payments")
            exception_writers = self._open_writers(exception_path, "reconciliation_exceptions")

            generated_count = 0
            reversals = []
            bank_count = 0
            merchant_payment_count = 0
            exception_count = 0
            settlement_totals: dict[str, dict] = {}
            anomaly_counts = {"missing": 0, "negative_amount": 0, "bad_timestamp": 0, "invalid_status": 0}
            first_batch = True
            for start in range(0, self.config.target_transactions, self.config.batch_size):
                batch_count = min(self.config.batch_size, self.config.target_transactions - start)
                records = generate_transactions(
                    batch_count,
                    self.config.seed + start,
                    anomaly_rate=anomaly_rate if include_anomalies else 0.0,
                )
                for record in records:
                    record["transaction_reference"] = f"TXF{self.config.seed}{generated_count:012d}"
                    record["external_reference"] = f"EXT-{generated_count:016d}"
                    record["customer_id"] = customers[generated_count % len(customers)]["customer_id"]
                    record["merchant_id"] = merchants[generated_count % len(merchants)]["merchant_id"]
                    record["transaction_channel"] = record["source_system"]
                    record["initiated_at"] = record["transaction_timestamp"]
                    record["completed_at"] = record["transaction_timestamp"]
                    record["transaction_description"] = record["transaction_type"]
                    record["source_record_id"] = record["transaction_id"]
                    record["created_at"] = record["transaction_timestamp"]
                reversals.extend(generate_reversals(records, self.config.seed + start))
                bank_records = generate_bank_transactions(records, self.config.seed + start)
                merchant_records = generate_merchant_payments(records, self.config.seed + start)
                exception_records = generate_reconciliation_exceptions(records, seed=self.config.seed + start)
                bank_count += len(bank_records)
                merchant_payment_count += len(merchant_records)
                exception_count += len(exception_records)
                for payment in merchant_records:
                    if payment.get("settlement_status") == "SETTLED":
                        merchant_id = str(payment["merchant_id"])
                        bucket = settlement_totals.setdefault(
                            merchant_id,
                            {"merchant_id": merchant_id, "currency": payment["currency"],
                             "settlement_amount": 0, "settlement_date": str(payment["payment_timestamp"])[:10]},
                        )
                        bucket["settlement_amount"] += Decimal(str(payment["amount"]))
                first_batch = generated_count == 0
                self._write_batch(bank_writers, bank_records, first_batch)
                self._write_batch(merchant_writers, merchant_records, first_batch)
                self._write_batch(exception_writers, exception_records, first_batch)
                self._write_batch(writers, records, first_batch)
                first_batch = False
                generated_count += len(records)
                manifest["actual_transaction_count"] = generated_count
                if generated_count % max(1, self.config.report_interval) == 0 or generated_count == self.config.target_transactions:
                    elapsed = time.perf_counter() - started
                    throughput = generated_count / elapsed if elapsed else 0
                    print(
                        f"RUN {run_id}: generated={generated_count}/{self.config.target_transactions} "
                        f"({generated_count/self.config.target_transactions:.1%}) "
                        f"elapsed={elapsed:.2f}s throughput={throughput:.0f}/s",
                        flush=True,
                        file=sys.stderr,
                    )

            self._close_writers(writers)
            self._close_writers(bank_writers)
            self._close_writers(merchant_writers)
            self._close_writers(exception_writers)
            row_counts["canonical_transactions"] = generated_count
            row_counts["customers"] = len(customers)
            row_counts["merchants"] = len(merchants)
            row_counts["reversals"] = len(reversals)
            row_counts["bank_transactions"] = bank_count
            row_counts["merchant_payments"] = merchant_payment_count
            row_counts["reconciliation_exceptions"] = exception_count

            if self.config.customers:
                file_names.extend(self._write_linked_dataset(run_dir, "customers", "customers", customers))
            if self.config.merchants:
                file_names.extend(self._write_linked_dataset(run_dir, "merchants", "merchants", merchants))
            if self.config.reversals:
                file_names.extend(self._write_linked_dataset(run_dir, "reversals", "reversals", reversals))
            settlement_records = []
            for index, (merchant_id, bucket) in enumerate(settlement_totals.items()):
                settlement_records.append({
                    "settlement_id": f"STL-{self.config.seed}-{index:010d}",
                    "settlement_reference": f"SET{self.config.seed}{index:010d}",
                    "merchant_id": merchant_id,
                    "settlement_account_reference": f"ACCT-{self.config.seed}-{index:08d}",
                    "settlement_amount": Decimal(str(bucket["settlement_amount"])).quantize(Decimal("0.01")),
                    "currency": bucket["currency"],
                    "settlement_date": bucket["settlement_date"],
                    "settlement_status": "COMPLETED",
                    "source_system": "Settlement-Simulator",
                    "created_at": f"{bucket['settlement_date']}T00:00:00",
                })
            row_counts["settlements"] = len(settlement_records)
            file_names.extend(self._write_linked_dataset(run_dir, "settlements", "settlements", settlement_records))

            for output in bank_path.iterdir():
                if output.is_file():
                    file_names.append(str(output))
            for output in merchant_path.iterdir():
                if output.is_file():
                    file_names.append(str(output))
            for output in exception_path.iterdir():
                if output.is_file():
                    file_names.append(str(output))

            for output in canonical_path.iterdir():
                if output.is_file():
                    file_names.append(str(output))
            manifest["dataset_names"] = sorted(set(self._dataset_names(row_counts)))
            manifest["row_counts"] = row_counts
            manifest["file_names"] = [str(Path(name).relative_to(run_dir)) if str(name).startswith(str(run_dir)) else str(name) for name in file_names]
            all_files = [run_dir / name for name in manifest["file_names"]]
            manifest["file_sizes"] = {str(Path(name).relative_to(run_dir)): (run_dir / name).stat().st_size for name in all_files if (run_dir / name).exists()}
            manifest["checksums"] = {str(Path(name).relative_to(run_dir)): sha256_file(run_dir / name) for name in all_files if (run_dir / name).exists()}
            elapsed = time.perf_counter() - started
            _, peak = tracemalloc.get_traced_memory()
            manifest.update({
                "end_time": time.time(),
                "elapsed_seconds": elapsed,
                "generation_throughput": generated_count / elapsed if elapsed else 0,
                "peak_memory_usage": peak,
                "generation_status": "COMPLETED",
                "anomaly_counts": anomaly_counts,
            })
            write_manifest(manifest_path, manifest)
            return manifest
        except BaseException as exc:
            manifest.update({
                "end_time": time.time(),
                "elapsed_seconds": time.perf_counter() - started,
                "generation_status": "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED",
                "error": f"{type(exc).__name__}: {exc}",
            })
            write_manifest(manifest_path, manifest)
            raise
        finally:
            tracemalloc.stop()

    @staticmethod
    def _dataset_names(row_counts: dict) -> list[str]:
        return list(row_counts.keys())

    def _open_writers(self, directory: Path, stem: str) -> dict:
        writers = {}
        for format_name in self.config.formats:
            path = directory / f"{stem}.{format_name}"
            if format_name == "csv":
                writers["csv"] = {"handle": path.open("w", encoding="utf-8", newline=""), "path": path, "header": True}
            elif format_name in {"json", "jsonl"}:
                writers[format_name] = {"handle": path.open("w", encoding="utf-8"), "path": path, "first": True}
            elif format_name == "parquet":
                writers["parquet"] = {"handle": None, "path": path}
        if "json" in writers:
            writers["json"]["handle"].write("[")
        return writers

    def _write_batch(self, writers: dict, records: list[dict], first_batch: bool) -> None:
        if not records:
            return
        frame = pd.DataFrame(records)
        if "csv" in writers:
            item = writers["csv"]
            frame.to_csv(item["handle"], index=False, header=item["header"])
            item["header"] = False
        if "jsonl" in writers:
            handle = writers["jsonl"]["handle"]
            for record in records:
                handle.write(json.dumps(record, default=str) + "\n")
        if "json" in writers:
            item = writers["json"]
            handle = item["handle"]
            for record in records:
                if not item["first"]:
                    handle.write(",")
                handle.write(json.dumps(record, default=str))
                item["first"] = False
        if "parquet" in writers:
            item = writers["parquet"]
            table = pa.Table.from_pandas(frame, preserve_index=False)
            normalized_fields = []
            normalized_columns = []
            for column_index, field in enumerate(table.schema):
                if pa.types.is_decimal(field.type):
                    values = table.column(column_index).to_pylist()
                    column = pa.array(
                        [None if value is None else Decimal(str(value)).quantize(Decimal("0.01")) for value in values],
                        type=pa.decimal128(18, 2),
                    )
                    field = pa.field(field.name, pa.decimal128(18, 2))
                else:
                    column = table.column(column_index)
                normalized_fields.append(field)
                normalized_columns.append(column)
            table = pa.Table.from_arrays(normalized_columns, schema=pa.schema(normalized_fields))
            if item["handle"] is None:
                item["handle"] = pq.ParquetWriter(item["path"], table.schema, compression=self.config.compression)
            item["handle"].write_table(table)

    def _close_writers(self, writers: dict) -> None:
        if "json" in writers:
            writers["json"]["handle"].write("]")
        for item in writers.values():
            handle = item["handle"]
            if handle is not None:
                if item["path"].suffix == ".parquet":
                    handle.close()
                else:
                    handle.close()

    def _write_linked_dataset(self, run_dir: Path, directory: str, name: str, records: list[dict]) -> list[str]:
        destination = run_dir / directory
        destination.mkdir(parents=True, exist_ok=True)
        files = []
        for format_name in self.config.formats:
            path = destination / f"{name}.{format_name}"
            frame = pd.DataFrame(records)
            if format_name == "csv":
                frame.to_csv(path, index=False)
            elif format_name == "json":
                path.write_text(json.dumps(records, default=str, indent=2), encoding="utf-8")
            elif format_name == "jsonl":
                with path.open("w", encoding="utf-8") as handle:
                    for record in records:
                        handle.write(json.dumps(record, default=str) + "\n")
            elif format_name == "parquet":
                frame.to_parquet(path, index=False, compression=self.config.compression)
            files.append(str(path))
        return files
