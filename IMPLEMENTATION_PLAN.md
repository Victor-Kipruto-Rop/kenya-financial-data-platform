# Platform Implementation Roadmap

This roadmap consolidates the proposed platform improvements with the current
repository status. It is an implementation plan, not a claim that every
capability below is already available. Existing functionality and known
readiness gaps are recorded in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)
and [docs/audit/REQUIREMENTS_REGISTER.md](docs/audit/REQUIREMENTS_REGISTER.md).

## Principles

- Preserve the existing generator, ingestion, warehouse, reconciliation and
  analytics interfaces unless a versioned change is necessary.
- Keep synthetic data clearly classified; synthetic quality checks are not
  evidence of real-world financial accuracy.
- Make processing reproducible, traceable and recoverable before adding
  predictive or fraud-related features.
- Keep fund movement out of scope. Reconciliation may identify discrepancies
  and record decisions, but must never transfer or alter funds.
- Prefer DuckDB and local execution for development; keep Snowflake and
  service-backed orchestration optional.
- Add functionality in independently testable increments, with explicit
  acceptance evidence and no silent fallbacks.

## Phase 0 — Close existing readiness gaps

Prioritize the issues already identified by the repository audits before
expanding scope:

- Add dedicated monetary rounding, precision-boundary, reversal and financial
  integrity tests.
- Prove that failed quality gates prevent invalid data from reaching
  publication.
- Exercise interrupted ingestion and retry/recovery paths with failure
  injection.
- Verify Prefect against a server/work pool, including retries, run history and
  scheduled execution; otherwise label it local-only.
- Configure and verify real warehouse-backed analytics dashboards, or clearly
  document that Metabase is not yet a configured deliverable.
- Establish explicit access controls for remotely exposed analytics and
  operational interfaces.
- Preserve the distinction between local backup/restore evidence and
  off-host, scheduled recovery with defined RPO/RTO.

**Exit criteria:** critical financial and quality gates have focused tests;
operational limitations are either verified or explicitly reported as blocked;
no staging/production-readiness claim exceeds the available evidence.

## Phase 1 — Contracts, configuration and traceability

- Centralize environment-specific settings and validate configuration at
  startup.
- Define versioned contracts for canonical transactions and related datasets.
- Keep source adapters behind a consistent interface, and storage operations
  behind a small abstraction without obscuring DuckDB behavior.
- Add a stable pipeline execution ID and propagate it through generation,
  ingestion, validation, reconciliation and warehouse metadata.
- Record dataset, schema version, source, run, checksums and processing times
  in manifests and warehouse metadata.
- Define explicit component dependencies and development/test/staging/
  production configuration boundaries.

**Exit criteria:** each processed dataset has a documented schema and
provenance; incompatible inputs fail visibly; a run can be traced end to end.

## Phase 2 — Canonical financial ecosystem generation

Extend the existing seeded, batched generator rather than generating unrelated
full-sized tables:

- Generate canonical transactions first, then derive linked customers,
  merchants, branches, accounts, bank postings, merchant payments, lifecycle
  events, reversals, settlements and settlement allocations.
- Add configurable distributions, historical ranges, channel/institution
  variation, merchant concentration, peak-hour and weekday patterns.
- Support controlled late/out-of-order/duplicate events, missing records,
  reversals and settlement discrepancies through named generation profiles.
- Make randomness deterministic by seed and record the seed, configuration,
  counts and checksums in a generation manifest.
- Add resumable batch checkpoints and disk-space/performance reporting.

**Exit criteria:** linked datasets satisfy referential and financial integrity
tests at development, functional, integration and performance sizes; benchmark
generation independently at 1k, 10k, 100k and 1m canonical transactions. A
million-row benchmark is not an end-to-end scalability claim unless all
downstream stages are measured too.

## Phase 3 — Reusable, recoverable ingestion

- Standardize CSV, JSON, JSONL and Parquet readers behind a source adapter
  contract; support configurable parsing, compression and file naming rules.
- Add bounded batch processing, discovery, checksums, schema compatibility,
  duplicate-file detection and idempotent retries.
- Track source files and batches, including partial-file detection, counts,
  errors, duration and execution IDs.
- Preserve invalid records and actionable reasons in quarantine/dead-letter
  storage; support late arrivals, backfills and safe reprocessing.
- Apply configurable file/data-volume limits and surface failures explicitly.

**Exit criteria:** repeated ingestion is idempotent; interrupted and malformed
inputs are recoverable or quarantined; batch manifests reconcile to processed,
rejected and skipped counts.

## Phase 4 — Quality, governance and lineage

- Expand registered quality rules for schema, nulls, uniqueness, references,
  currencies, timestamps, precision, ranges, business rules and cross-source
  consistency.
- Record rule-level results, thresholds, severity and dataset-level scores.
- Provide profiling for distributions, missingness and outliers, plus
  configurable statistical anomaly indicators.
- Add quality history, freshness/completeness monitoring, schema evolution,
  data classification and source-to-model lineage.
- Explain that completeness, validity, uniqueness, consistency and freshness
  can be measured, while synthetic data cannot establish real-world accuracy.
- Keep anomaly indicators separate from fraud determinations.

**Exit criteria:** contracts and quality gates run at ingestion and layer
boundaries; invalid records remain inspectable; quality scorecards report their
dimensions and limitations.

## Phase 5 — Reconciliation and exception operations

- Keep reconciliation an independent subsystem with configurable exact,
  composite and timestamp-tolerant matching rules.
- Add amount/currency/merchant evidence, controlled fuzzy matching and
  one-to-many or many-to-one matching only where an explicit business rule
  permits it.
- Persist confidence evidence and human-readable explanations; never
  auto-approve ambiguous matches.
- Classify and prioritize missing records, duplicates, amount/status/reversal/
  settlement discrepancies, late postings and unmatched records.
- Track exception lifecycle, review decisions, run history and audit trail;
  support reprocessing and aging/trend analytics.

**Exit criteria:** matching outcomes are reproducible and explainable; ambiguous
cases require review; reconciliation has no fund-movement side effects.

## Phase 6 — Warehouse and dbt model maturity

- Maintain clear metadata, Bronze, Silver, reconciliation and Gold boundaries
  in DuckDB, with Snowflake as an optional adapter.
- Add reviewed, versioned migrations and layer-level schema/quality checks.
- Build and test transaction, bank, merchant-payment, reversal, settlement,
  reconciliation, customer and merchant facts/dimensions, plus daily financial,
  merchant, exception, quality and anomaly marts as supported by source data.
- Add dbt sources, staging/intermediate/fact/dimension/mart layers, source
  freshness, tests, documentation and lineage.
- Adopt incremental models, snapshots/SCD behavior and partition-aware
  processing only where measured workloads justify the added state and
  operational complexity.
- Document and test backup/restore and warehouse health checks.

**Exit criteria:** dbt builds and tests pass from a clean local warehouse;
published models have contracts and documentation; incremental reruns are
correct and repeatable.

## Phase 7 — Orchestration and operational analytics

- Compose modular Prefect flows from reusable tasks with parameters,
  dependencies, timeouts, retries, concurrency limits and backfill support.
- Provide independent generation, ingestion, validation, standardization,
  reconciliation, dbt, quality-reporting and benchmark flows, plus an
  end-to-end flow.
- Persist execution metadata and expose failure/completion notifications and
  recovery actions.
- Make dashboards use verified warehouse queries for financial overview,
  merchant performance, reconciliation, settlements, data quality, channels,
  reversals and operational performance.

**Exit criteria:** local and server-backed execution behavior is documented;
dashboard values are compared with reference SQL queries; failed runs are
visible and recoverable.

## Phase 8 — Security, delivery and scale

- Keep secrets outside source/configuration files and use deployment-provided
  secret management.
- Enforce synthetic-data classification, least-privilege access, masking where
  applicable, secure logging, input validation, audit and retention policies.
- Require explicit authorization and privacy assessment before any real
  personal or financial data is introduced.
- Maintain reproducible packaging, Docker execution, migrations, CI checks,
  dependency scanning, formatting, linting, typing and focused test suites.
- Benchmark generation, ingestion, validation, transformation,
  reconciliation and analytical queries independently; profile memory, disk
  use and query plans before parallelizing or adding infrastructure.
- Treat live Snowflake, off-host recovery and remote CI as external acceptance
  gates requiring their respective credentials and environments.

**Exit criteria:** CI gates cover contracts, unit/integration behavior,
financial integrity, recovery and dbt; documented performance results identify
hardware, row counts, formats and per-stage timings.

## Deferred until core reliability is established

Cloud warehouse expansion, API access, reusable feature engineering,
forecasting and fraud analytics are later-stage work. Any predictive or
fraud-related capability must be evaluated separately and must not present
simple statistical anomalies as proven fraud.
