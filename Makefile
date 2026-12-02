.PHONY: help setup verify test lint format generate ingest transform pipeline warehouse-check reconcile doctor quality-scorecard docs docker-build docker-up docker-down clean dbt-run dbt-test benchmark backup

COUNT ?= 1000
SEED ?= 42
BATCH ?= 50000
FORMAT ?= parquet
BACKUP_PATH ?= warehouse/backups/financial-$(shell date +%Y%m%d-%H%M%S).duckdb

help:
	@echo "setup verify test lint format generate ingest transform pipeline warehouse-check reconcile doctor quality-scorecard dbt-run dbt-test benchmark docs docker-build docker-up docker-down clean"

setup:
	python3 -m venv .venv && .venv/bin/python -m pip install -e .

verify:
	.venv/bin/python scripts/check_warehouse.py

test:
	.venv/bin/python -m pytest

lint:
	.venv/bin/python -m compileall -q src scripts dashboards

format:
	.venv/bin/python -m compileall -q src scripts dashboards

generate:
	.venv/bin/python scripts/run_pipeline.py --count 1000 --formats csv jsonl parquet

ingest:
	.venv/bin/python scripts/run_pipeline.py --skip-generate

transform:
	.venv/bin/python -c "from src.warehouse.transform import refresh_gold; print(refresh_gold('warehouse/database/financial.duckdb'))"

pipeline:
	.venv/bin/python scripts/run_pipeline.py --count 1000 --formats csv jsonl parquet

warehouse-check:
	.venv/bin/python scripts/check_warehouse.py

reconcile:
	.venv/bin/python scripts/reconcile.py

doctor:
	.venv/bin/python scripts/doctor.py

quality-scorecard:
	.venv/bin/python scripts/quality_scorecard.py

dbt-run:
	.venv/bin/python scripts/run_locked.py --cwd transformations/dbt_project -- ../../.venv/bin/dbt run --profiles-dir . --target dev

dbt-test:
	.venv/bin/python scripts/run_locked.py --cwd transformations/dbt_project -- ../../.venv/bin/dbt test --profiles-dir . --target dev

benchmark:
	.venv/bin/python -m pytest -q tests/test_performance.py

backup:
	.venv/bin/python scripts/warehouse_backup.py backup --backup-path $(BACKUP_PATH)

docs:
	@find docs -type f -maxdepth 3 -print | sort

docker-build:
	docker build -t kenya-financial-data-platform .

docker-up:
	docker compose up --build

docker-down:
	docker compose down

clean:
	rm -rf .pytest_cache .coverage htmlcov

generate-data:
	.venv/bin/python -m src.generators.cli generate --records $(COUNT) --seed $(SEED) --batch-size $(BATCH) --format $(FORMAT)
