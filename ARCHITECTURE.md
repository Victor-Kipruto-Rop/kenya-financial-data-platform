# Architecture

## System boundaries

The platform is a modular local-first pipeline:

1. `src/generators` creates clearly labeled synthetic transaction files.
2. `src/ingestion` discovers CSV, JSON, JSONL, and Parquet inputs, validates and batches records, tracks source checksums, inserts Bronze rows, and quarantines invalid records.
3. `src/validation` applies the authoritative Python record-validation rules.
4. `src/warehouse` initializes DuckDB schemas and refreshes Silver and Gold.
5. `transformations/dbt_project` contains the dbt staging, intermediate, and mart definitions for an optional dbt runtime.
6. `src/orchestration` provides a directly executable Prefect-compatible flow. The local fallback calls the same real services.
7. `src/snowflake` provides credential-gated optional live-loading and status interfaces.
8. `dashboards/app.py` queries the real DuckDB warehouse.

## Data flow

Synthetic files -> raw storage -> batch ingestion -> Bronze -> Python/dbt validation -> Silver -> Gold fact and summary tables -> Streamlit.

## Storage

Raw and processed files remain outside the warehouse. DuckDB persists under `warehouse/database/`. Rejected payloads are retained in the Bronze rejected table. Source checksums and pipeline run metadata are stored in the `operations` schema.

## External dependencies

Prefect, dbt, Streamlit, and Snowflake are optional or credential-gated. Local generation, ingestion, warehouse transformation, tests, and dashboards use installed core dependencies. Live Snowflake loading requires real credentials and the `cloud` extra.
