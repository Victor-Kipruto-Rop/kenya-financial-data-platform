import json
import os
import runpy
import sys
from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace

import pandas as pd
import pytest

from src.common import config as common_config
from src.generators.cli import main
from src.generators.config import GeneratorConfig, format_tuple
from src.generators.engine import GenerationEngine
from src.generators.identifiers import transaction_id, transaction_reference
from src.generators.profiles import PROFILES, get_profile
from src.generators.synthetic_transactions import (
    _weighted_choice,
    generate_bank_transactions,
    generate_customers,
    generate_merchant_payments,
    generate_merchants,
    generate_reconciliation_exceptions,
    generate_reversals,
    generate_settlements,
    write_synthetic_dataset,
)
from src.generators.validation import validate_run
from src.ingestion.contracts import SYNTHETIC_TRANSACTIONS_V1
from src.ingestion.pipeline import (
    _decimal,
    _timestamp,
    discover_files,
    read_batches,
)
from src.orchestration.flow import prefect_full_pipeline, run_full_pipeline
from src.reconciliation.engine import ReconciliationEngine
from src.snowflake.config import SnowflakeConfig
from src.snowflake.loader import connect
from src.validation.pandera_adapter import validate_with_pandera
from src.validation.report import build_quality_report, write_quality_report
from src.validation.rules import validate_record
from src.warehouse.database import Warehouse


def test_generator_config_validation_and_format_tuple():
    assert format_tuple("csv, JSONL") == ("csv", "jsonl")
    assert format_tuple(("csv", "json")) == ("csv", "json")
    bad_configs = [
        {"target_transactions": -1},
        {"batch_size": 0},
        {"anomaly_rate": -0.1},
        {"profile": "unknown"},
        {"formats": ("xml",)},
    ]
    for kwargs in bad_configs:
        with pytest.raises(ValueError):
            GeneratorConfig(**kwargs)


def test_profiles_identifiers_and_contract():
    assert get_profile("clean").anomaly_rate == 0.0
    with pytest.raises(ValueError):
        get_profile("missing")
    assert set(PROFILES) == {"clean", "realistic", "anomaly"}
    assert transaction_id(42, 3).startswith("SYN-")
    assert transaction_reference(42, 3) == "TXF42000000000003"
    assert SYNTHETIC_TRANSACTIONS_V1.version == "1.0"


def test_customer_merchant_reversal_and_linked_generators():
    customers = generate_customers(3, 11)
    merchants = generate_merchants(3, 11)
    assert len(customers) == len(merchants) == 3
    tx = [{
        "transaction_id": "TX-1",
        "transaction_reference": "TXF110000000001",
        "transaction_type": "Merchant Payment",
        "transaction_status": "reversed",
        "transaction_timestamp": "2025-01-01T10:00:00",
        "amount": Decimal("100.00"),
        "fee": Decimal("1.00"),
        "currency": "KES",
        "merchant_id": merchants[0]["merchant_id"],
        "customer_id": customers[0]["customer_id"],
    }]
    reversals = generate_reversals(tx, 11)
    bank = generate_bank_transactions(tx, 11)
    payments = generate_merchant_payments(tx, 11)
    settlements = generate_settlements(payments, 11)
    exceptions = generate_reconciliation_exceptions(tx, bank, payments, 11)
    assert reversals and reversals[0]["reversal_amount"] == Decimal("100.00")
    assert isinstance(bank, list)
    assert isinstance(payments, list)
    assert isinstance(settlements, list)
    assert isinstance(exceptions, list)


@pytest.mark.parametrize("profile", ["clean", "realistic", "anomaly"])
def test_generation_engine_all_profiles_and_formats(tmp_path, profile):
    config = GeneratorConfig(
        target_transactions=12,
        batch_size=5,
        seed=123,
        profile=profile,
        anomaly_rate=0.1 if profile == "realistic" else 0.03,
        output_directory=tmp_path,
        formats=("csv", "json", "jsonl", "parquet"),
        report_interval=5,
    )
    manifest = GenerationEngine(config).generate()
    assert manifest["generation_status"] == "COMPLETED"
    assert manifest["actual_transaction_count"] == 12
    run_dir = tmp_path / f"run_id={manifest['run_id']}"
    assert run_dir.exists()
    assert (run_dir / "mpesa" / "transactions.csv").exists()
    assert (run_dir / "mpesa" / "transactions.json").exists()
    assert (run_dir / "mpesa" / "transactions.jsonl").exists()
    assert (run_dir / "mpesa" / "transactions.parquet").exists()


def test_generation_engine_suffix_and_failure(tmp_path, monkeypatch):
    import src.generators.engine as engine_module

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2025, 1, 1, tzinfo=tz)

    monkeypatch.setattr(engine_module, "datetime", FixedDateTime)
    (tmp_path / "run_id=20250101_000000_77").mkdir()
    (tmp_path / "run_id=20250101_000000_77_1").mkdir()
    config = GeneratorConfig(
        target_transactions=1,
        batch_size=1,
        seed=77,
        profile="clean",
        include_anomalies=True,
        anomaly_rate=0.1,
        output_directory=tmp_path,
        formats=("csv",),
        report_interval=1,
    )
    first = GenerationEngine(config).generate()
    GenerationEngine(config).generate()
    assert first["run_id"] in {p.name.split("=", 1)[1] for p in tmp_path.iterdir() if p.is_dir()}
    assert any("_1" in p.name for p in tmp_path.iterdir() if p.is_dir())

    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr("src.generators.engine.generate_transactions", interrupted)
    failed_config = GeneratorConfig(
        target_transactions=1,
        batch_size=1,
        seed=78,
        profile="clean",
        output_directory=tmp_path,
        formats=("csv",),
    )
    with pytest.raises(KeyboardInterrupt):
        GenerationEngine(failed_config).generate()


def test_cli_profiles_runs_validate_and_generate(tmp_path, monkeypatch):
    assert main(["profiles"]) == 0
    monkeypatch.chdir(tmp_path)
    assert main(["runs"]) == 0
    with pytest.raises(ValueError):
        main(["validate", "--run-id", "missing"])

    output = tmp_path / "generated"
    assert main([
        "generate", "--records", "4", "--batch-size", "2",
        "--seed", "90", "--profile", "clean", "--format", "csv",
        "--output", str(output),
    ]) == 0
    run_dirs = list(output.glob("run_id=*"))
    assert run_dirs
    run_id = run_dirs[0].name.split("=", 1)[1]
    assert main(["validate", "--run-id", run_id, "--root", str(output)]) == 0


def test_validate_run_manifest_missing_checksum_and_status(tmp_path):
    missing_manifest = tmp_path / "run_id=missing"
    missing_manifest.mkdir(parents=True)
    (missing_manifest / "manifests").mkdir()
    result = validate_run(tmp_path, "missing")
    assert result["status"] == "FAIL"

    run_dir = tmp_path / "run_id=bad"
    (run_dir / "manifests").mkdir(parents=True)
    (run_dir / "mpesa").mkdir()
    transaction = run_dir / "mpesa" / "transactions.csv"
    pd.DataFrame([
        {"transaction_id": None, "amount": "10", "transaction_timestamp": "2025-01-01"},
        {"transaction_id": None, "amount": "10", "transaction_timestamp": "2025-01-01"},
    ]).to_csv(transaction, index=False)
    manifest = {
        "checksums": {"mpesa/transactions.csv": "wrong"},
        "requested_transaction_count": 1,
        "generation_status": "FAILED",
    }
    (run_dir / "manifests" / "manifest.json").write_text(json.dumps(manifest))
    result = validate_run(tmp_path, "bad")
    assert result["status"] == "FAIL"
    assert (run_dir / "manifests" / "validation.json").exists()


@pytest.mark.parametrize("suffix", ["jsonl", "json", "parquet"])
def test_validate_run_supported_transaction_formats(tmp_path, suffix):
    run_dir = tmp_path / "run_id=format"
    (run_dir / "manifests").mkdir(parents=True)
    (run_dir / "mpesa").mkdir()
    frame = pd.DataFrame([{"transaction_id": "TX-1", "amount": "10"}])
    path = run_dir / "mpesa" / f"transactions.{suffix}"
    if suffix == "jsonl":
        frame.to_json(path, orient="records", lines=True)
    elif suffix == "json":
        frame.to_json(path, orient="records")
    else:
        frame.to_parquet(path, index=False)
    manifest = {"checksums": {}, "requested_transaction_count": 1, "generation_status": "COMPLETED"}
    (run_dir / "manifests" / "manifest.json").write_text(json.dumps(manifest))
    assert validate_run(tmp_path, "format")["status"] == "PASS"


def test_ingestion_helpers_discovery_and_invalid_values(tmp_path):
    csv_path = tmp_path / "input.csv"
    csv_path.write_text("transaction_id\nTX-1\n")
    assert discover_files(tmp_path)[0].name == "input.csv"
    assert _timestamp("not-a-time") is None
    assert _timestamp(datetime(2025, 1, 1)) is not None
    assert _decimal("bad") is None
    assert _decimal(Decimal("12.34")) == Decimal("12.34")
    assert len(list(read_batches(csv_path, 10))) == 1
    with pytest.raises(ValueError):
        list(read_batches(tmp_path / "input.txt", 10))


def test_validation_rules_cover_each_branch():
    base = {
        "transaction_id": "TX",
        "amount": "10",
        "fee": "1",
        "currency": "KES",
        "transaction_status": "completed",
        "transaction_timestamp": "2025-01-01T00:00:00",
        "source_system": "test",
    }
    assert validate_record(base)[0]
    cases = [
        {"transaction_id": ""},
        {"amount": "bad"},
        {"amount": "0"},
        {"fee": "bad"},
        {"fee": "-1"},
        {"currency": None},
        {"transaction_status": "bad"},
        {"transaction_timestamp": "bad"},
        {"source_system": None},
    ]
    for change in cases:
        record = dict(base)
        record.update(change)
        assert not validate_record(record)[0]
    old = dict(base)
    old["transaction_timestamp"] = datetime(1800, 1, 1)
    assert not validate_record(old)[0]


def test_quality_report_and_validation_report(tmp_path):
    db_path = tmp_path / "quality.duckdb"
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    report_path = tmp_path / "quality.json"
    report = write_quality_report(db_path, report_path)
    assert report["valid_records"] == 0
    assert build_quality_report(db_path) == report
    assert json.loads(report_path.read_text()) == report


def test_reconciliation_error_and_unmatched_branches(tmp_path):
    engine = ReconciliationEngine(tmp_path / "rec.duckdb")
    assert engine._timestamp("bad") is None
    assert engine._timestamp(datetime(2025, 1, 1)) is not None
    source_a = [
        {"transaction_id": "A", "amount": "100", "currency": "KES", "transaction_timestamp": "2025-01-01T10:00:00"},
        {"transaction_id": "B", "amount": "bad", "currency": "KES", "transaction_timestamp": "bad"},
        {"transaction_id": "C", "amount": "30", "currency": "USD", "transaction_timestamp": "2025-01-01T11:00:00"},
    ]
    source_b = [
        {"transaction_id": "A", "amount": "100", "currency": "USD", "transaction_timestamp": "2025-01-01T10:00:00"},
        {"transaction_id": "D", "amount": "40", "currency": "KES", "transaction_timestamp": "2025-01-01T12:00:00"},
    ]
    report = engine.reconcile(source_a, source_b)
    assert report["counts"]["currency_mismatch"] == 1
    assert report["counts"]["unmatched_source_a"] >= 1
    assert report["counts"]["unmatched_source_b"] >= 1


def test_pandera_invalid_contract(tmp_path):
    valid, failures = validate_with_pandera([{
        "transaction_id": "TX",
        "amount": "not-a-number",
        "fee": "-1",
        "currency": "EUR",
        "transaction_status": "unknown",
        "source_system": "test",
    }])
    assert valid == []
    assert failures


def test_snowflake_config_and_missing_private_key(monkeypatch):
    config = SnowflakeConfig(
        account="acct", user="user", authenticator="SNOWFLAKE_JWT",
        private_key_path="/missing/key.pem", role="role",
        warehouse="wh", database="db", schema="ANALYTICS",
    )
    assert config.is_complete()
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "acct")
    monkeypatch.setenv("SNOWFLAKE_USER", "user")
    monkeypatch.setenv("SNOWFLAKE_ROLE", "role")
    monkeypatch.setenv("SNOWFLAKE_WAREHOUSE", "wh")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "db")
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_PATH", "/missing/key.pem")
    assert SnowflakeConfig.from_environment().is_complete()
    with pytest.raises(FileNotFoundError):
        connect()


def test_common_config_validation(monkeypatch):
    common_config.WAREHOUSE_BACKEND = "invalid"
    with pytest.raises(ValueError):
        common_config.validate_local_config()
    common_config.WAREHOUSE_BACKEND = "duckdb"
    common_config.validate_local_config()
    assert common_config.SnowflakeConfig().is_configured is False


def test_orchestration_plain_and_prefect_tasks(tmp_path):
    db_path = tmp_path / "flow.duckdb"
    result = run_full_pipeline(count=5, seed=55, formats=("csv",), db_path=db_path)
    assert result["gold"]["fact_transactions"] >= 0
    assert prefect_full_pipeline is not None
    prefect_result = prefect_full_pipeline.fn(count=5, seed=56, formats=("csv",), db_path=str(db_path))
    assert prefect_result["gold"]["fact_transactions"] >= 0


def test_migration_checksum_changed_branch(tmp_path, monkeypatch):
    db_path = tmp_path / "migration.duckdb"
    warehouse = Warehouse(db_path)
    warehouse.initialize()
    monkeypatch.setattr(
        "src.warehouse.database.sha256",
        lambda _: SimpleNamespace(hexdigest=lambda: "changed-checksum"),
    )
    with pytest.raises(RuntimeError, match="changed after"):
        warehouse.initialize()


def test_weighted_choice_fallback_and_all_writer_formats(tmp_path):
    class FixedRng:
        def random(self):
            return 1.0

    assert _weighted_choice(FixedRng(), [("only", 0.5)]) == "only"
    outputs = write_synthetic_dataset(
        tmp_path,
        count=100,
        seed=999,
        start_date=datetime(2025, 1, 1),
        end_date=datetime(2025, 1, 2),
        anomaly_rate=0.5,
        formats=("csv", "json", "jsonl", "parquet"),
    )
    assert set(outputs) == {"csv", "json", "jsonl", "parquet"}
    assert all(path.exists() for path in outputs.values())


def test_exception_amount_branch_and_reconciliation_invalid_amount(tmp_path):
    tx = [{
        "transaction_id": "TX",
        "transaction_reference": "TX-1",
        "amount": Decimal("100.00"),
        "currency": "KES",
        "transaction_timestamp": "2025-01-01T10:00:00",
    }] * 1000
    exceptions = generate_reconciliation_exceptions(tx, seed=12345)
    assert any(item["exception_type"] in {"AMOUNT_MISMATCH", "REVERSAL_MISMATCH"} for item in exceptions)

    engine = ReconciliationEngine(tmp_path / "invalid.duckdb")
    result = engine._classify(
        {"transaction_id": "A", "amount": "bad", "currency": "KES"},
        {"transaction_id": "B", "amount": "10", "currency": "KES"},
        "composite",
    )
    assert result["outcome"] == "amount_mismatch"


def test_validation_run_jsonl_exception_and_missing_file(tmp_path):
    run_dir = tmp_path / "run_id=edges"
    (run_dir / "manifests").mkdir(parents=True)
    (run_dir / "mpesa").mkdir()
    (run_dir / "mpesa" / "transactions.jsonl").write_text("not-json-lines\n")
    manifest = {
        "checksums": {"mpesa/missing.csv": "bad"},
        "requested_transaction_count": 1,
        "generation_status": "FAILED",
    }
    (run_dir / "manifests" / "manifest.json").write_text(json.dumps(manifest))
    result = validate_run(tmp_path, "edges")
    assert result["status"] == "FAIL"

    corrupt = tmp_path / "run_id=corrupt"
    (corrupt / "manifests").mkdir(parents=True)
    (corrupt / "mpesa").mkdir()
    (corrupt / "mpesa" / "transactions.csv").write_text("bad\n")
    manifest["checksums"] = {}
    manifest["generation_status"] = "COMPLETED"
    (corrupt / "manifests" / "manifest.json").write_text(json.dumps(manifest))
    result = validate_run(tmp_path, "corrupt")
    assert result["status"] == "FAIL"


def test_ingestion_parquet_json_and_internal_continue(tmp_path, monkeypatch):
    json_path = tmp_path / "input.json"
    json_path.write_text(json.dumps([{"transaction_id": "TX"}]))
    assert len(list(read_batches(json_path, 10))) == 1
    parquet_path = tmp_path / "input.parquet"
    pd.DataFrame([{"transaction_id": "TX"}]).to_parquet(parquet_path)
    assert len(list(read_batches(parquet_path, 10))) == 1

    csv_path = tmp_path / "bad-date.csv"
    pd.DataFrame([{
        "transaction_id": "TX-BAD",
        "transaction_type": "test",
        "sender": "sender",
        "receiver": "receiver",
        "amount": "10",
        "fee": "1",
        "currency": "KES",
        "transaction_status": "completed",
        "transaction_timestamp": "bad",
        "source_system": "test",
    }]).to_csv(csv_path, index=False)
    monkeypatch.setattr(
        "src.ingestion.pipeline.validate_record",
        lambda record: (True, []),
    )
    from src.ingestion.pipeline import ingest_file
    report = ingest_file(csv_path, db_path=tmp_path / "continue.duckdb")
    assert report["rows_discovered"] == 1
    assert report["rows_ingested"] == 0


def test_cli_validate_runs_and_main_entrypoint(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "raw" / "generated").mkdir(parents=True)
    bad_manifest = tmp_path / "data" / "raw" / "generated" / "run_id=bad"
    bad_manifest.mkdir()
    (bad_manifest / "manifests").mkdir()
    (bad_manifest / "manifests" / "manifest.json").write_text("{invalid")
    assert main(["runs"]) == 0

    run_dir = tmp_path / "run_id=cli"
    (run_dir / "manifests").mkdir(parents=True)
    (run_dir / "mpesa").mkdir()
    (run_dir / "mpesa" / "transactions.csv").write_text("transaction_id\nTX-1\n")
    (run_dir / "manifests" / "manifest.json").write_text(json.dumps({
        "checksums": {},
        "requested_transaction_count": 1,
        "generation_status": "COMPLETED",
    }))
    assert main(["validate", "--run-id", "cli", "--root", str(tmp_path)]) == 0

    failed_dir = tmp_path / "run_id=failed"
    (failed_dir / "manifests").mkdir(parents=True)
    (failed_dir / "mpesa").mkdir()
    (failed_dir / "manifests" / "manifest.json").write_text(json.dumps({
        "checksums": {},
        "requested_transaction_count": 0,
        "generation_status": "FAILED",
    }))
    assert main(["validate", "--run-id", "failed", "--root", str(tmp_path)]) == 1
    with pytest.raises(ValueError):
        main(["validate", "--run-id", "missing", "--root", str(tmp_path)])

    monkeypatch.setattr(sys, "argv", ["src/generators/cli.py", "profiles"])
    with pytest.raises(SystemExit):
        runpy.run_module("src.generators.cli", run_name="__main__")


def test_optional_import_failure_branches(tmp_path, monkeypatch):
    os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "true"
    real_import = __import__

    def blocked_import(name, *args, **kwargs):
        if name.startswith("pandera"):
            raise ImportError("blocked")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", blocked_import)
    with pytest.raises(RuntimeError, match="quality extra"):
        validate_with_pandera([])

    key = tmp_path / "key.pem"
    key.write_text("synthetic")
    monkeypatch.setattr("builtins.__import__", real_import)
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "acct")
    monkeypatch.setenv("SNOWFLAKE_USER", "user")
    monkeypatch.setenv("SNOWFLAKE_ROLE", "role")
    monkeypatch.setenv("SNOWFLAKE_WAREHOUSE", "wh")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "db")
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_PATH", str(key))
    with pytest.raises(RuntimeError, match="cloud extra"):
        connect()


def test_orchestration_optional_import_branch(monkeypatch):
    real_import = __import__

    def blocked_import(name, *args, **kwargs):
        if name == "prefect" or name.startswith("prefect."):
            raise ImportError("blocked")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", blocked_import)
    namespace = runpy.run_module("src.orchestration.flow", run_name="audit_optional_import")
    assert namespace["prefect_full_pipeline"] is None


def test_validate_run_duplicate_and_unknown_suffix(tmp_path):
    run_dir = tmp_path / "run_id=final"
    (run_dir / "manifests").mkdir(parents=True)
    (run_dir / "mpesa").mkdir()
    (run_dir / "mpesa" / "transactions.bin").write_text("binary")
    frame = pd.DataFrame([
        {"transaction_id": "duplicate", "amount": "10"},
        {"transaction_id": "duplicate", "amount": "10"},
    ])
    frame.to_csv(run_dir / "mpesa" / "transactions.csv", index=False)
    (run_dir / "manifests" / "manifest.json").write_text(json.dumps({
        "checksums": {},
        "requested_transaction_count": 2,
        "generation_status": "COMPLETED",
    }))
    result = validate_run(tmp_path, "final")
    assert result["status"] == "FAIL"


def test_snowflake_connector_success(tmp_path, monkeypatch):
    key = tmp_path / "key.pem"
    key.write_text("synthetic")
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "acct")
    monkeypatch.setenv("SNOWFLAKE_USER", "user")
    monkeypatch.setenv("SNOWFLAKE_ROLE", "role")
    monkeypatch.setenv("SNOWFLAKE_WAREHOUSE", "wh")
    monkeypatch.setenv("SNOWFLAKE_DATABASE", "db")
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_PATH", str(key))
    fake_connector = SimpleNamespace(connect=lambda **kwargs: kwargs)
    snowflake_module = SimpleNamespace(connector=fake_connector)
    sys.modules["snowflake"] = snowflake_module
    sys.modules["snowflake.connector"] = fake_connector
    connection = connect()
    assert connection["account"] == "acct"
