from src.generators.config import GeneratorConfig
from src.generators.engine import GenerationEngine
from src.generators.synthetic_transactions import (
    generate_bank_transactions,
    generate_merchant_payments,
    generate_reconciliation_exceptions,
    generate_settlements,
    generate_transactions,
    write_synthetic_dataset,
)
from src.generators.validation import validate_run


def test_generation_is_reproducible():
    first = generate_transactions(count=20, seed=7)
    second = generate_transactions(count=20, seed=7)
    assert first == second


def test_generator_creates_csv(tmp_path):
    outputs = write_synthetic_dataset(tmp_path, count=25, seed=11, formats=("csv",))
    assert outputs["csv"].exists()
    assert outputs["csv"].stat().st_size > 0


def test_generator_creates_jsonl(tmp_path):
    outputs = write_synthetic_dataset(tmp_path, count=25, seed=12, formats=("jsonl",))
    lines = outputs["jsonl"].read_text(encoding="utf-8").splitlines()
    assert len(lines) == 25


def test_batched_run_creates_manifest_and_validates(tmp_path):
    manifest = GenerationEngine(GeneratorConfig(
        target_transactions=100,
        batch_size=20,
        seed=77,
        profile="clean",
        anomaly_rate=0.0,
        output_directory=tmp_path,
        formats=("parquet",),
    )).generate()

    assert manifest["generation_status"] == "COMPLETED"
    assert manifest["actual_transaction_count"] == 100
    assert (tmp_path / f"run_id={manifest['run_id']}" / "manifests" / "manifest.json").exists()
    report = validate_run(tmp_path, manifest["run_id"])
    assert report["status"] == "PASS"


def test_related_datasets_are_linked():
    transactions = generate_transactions(count=20, seed=314)
    for index, transaction in enumerate(transactions):
        transaction["transaction_reference"] = f"TX-{index}"
        transaction["customer_id"] = f"CUST-{index % 5}"
        transaction["merchant_id"] = f"MER-{index % 3}"

    bank = generate_bank_transactions(transactions, seed=314)
    merchant_payments = generate_merchant_payments(transactions, seed=314)
    settlements = generate_settlements(merchant_payments, seed=314)
    exceptions = generate_reconciliation_exceptions(transactions, seed=314)

    assert all(record["original_transaction_reference"] in {
        transaction["transaction_reference"] for transaction in transactions
    } for record in bank)
    assert all(record["transaction_reference"] in {
        transaction["transaction_reference"] for transaction in transactions
    } for record in merchant_payments)
    assert all(record["merchant_id"] for record in settlements)
    assert all(record["transaction_reference"] in {
        transaction["transaction_reference"] for transaction in transactions
    } for record in exceptions)
