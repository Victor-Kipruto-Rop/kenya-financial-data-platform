# Implementation Plan

## Phase 0: Audit and architecture

- [x] Inspect repository structure and source files.
- [x] Record dependency, runtime, Docker, warehouse, dbt and Prefect state.
- [x] Record tested and missing capabilities.
- [x] Add versioned architecture decisions.

Acceptance: `SYSTEM_AUDIT.md` describes actual behavior and blockers.

## Phase 1: Engineering foundation

- Harden typed environment configuration and `make doctor`.
- Add consistent structured logging for pipeline stages.
- Preserve the existing CLI and Make interface.
- Add package and dependency checks.

Acceptance: clean `.venv` installation, tests, lint, and doctor command work.

## Phase 2: Storage and warehouse

- Add versioned migration files and migration history.
- Initialize `raw`, `bronze`, `silver`, `gold`, `analytics`, `audit`, `metadata` schemas.
- Preserve pipeline, ingestion, quality and reconciliation metadata.
- Keep warehouse SQL out of application modules.

Acceptance: initialization is repeatable and test-isolated.

## Phase 3: Generation and ingestion

- Add versioned transaction source contracts.
- Improve source registration and duplicate/reprocessing metadata.
- Preserve supported CSV, JSON, JSONL and Parquet behavior.
- Maintain Decimal handling and rejection evidence.

Acceptance: all formats ingest once and repeated execution does not duplicate transaction IDs.

## Phase 4: Data quality and transformation

- Implement centralized ingestion, Silver and Gold quality checks.
- Persist machine-readable quality metrics and failures.
- Add threshold policies and quarantine handling.
- Extend dbt tests and marts where connected to real tables.

Acceptance: invalid records remain visible and quality failures are not silent.

## Phase 5: Financial reconciliation

- Implement exact reference, amount/currency, time-window and composite matching.
- Classify matched, unmatched, mismatch, duplicate, reversal and ambiguous outcomes.
- Persist run IDs, source identifiers, confidence and evidence.
- Unit test each strategy.

Acceptance: reconciliation is deterministic and ambiguous matches are never marked successful.

## Phase 6: Orchestration and recovery

- Modularize generation, ingestion, Silver, Gold, dbt and reconciliation tasks.
- Preserve run IDs and pipeline status.
- Support retry, timeout, manual, backfill and full-pipeline execution.

Acceptance: failed tasks set failed pipeline status and local flow still works without Prefect.

## Phase 7: Snowflake

- Preserve credential-gated adapter.
- Test SQL construction and configuration only.
- Document that live loads require approved credentials and private key access.

Acceptance: no live-load claim without a real connection test.

## Phase 8: Analytics and observability

- Add SQL datasets for pipeline, quality and reconciliation operations.
- Extend dashboard queries to actual warehouse data.
- Provide health and diagnostic outputs.
- Record optional Prometheus/OpenTelemetry status.

Acceptance: users can inspect pipeline and data health through warehouse-backed assets.

## Phase 9: Production engineering

- Validate Docker build and Compose startup.
- Audit dependencies and CI coverage.
- Add benchmarks that report actual results only.
- Add security and recovery documentation.

Acceptance: local deployment and CI commands are repeatable.

## Phase 10: Final acceptance

- Run tests, dbt run/test, pipeline, Docker build, and doctor.
- Write final report with honest readiness classification.
- Record known limitations and next improvements.
