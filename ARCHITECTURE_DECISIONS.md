# Architecture Decisions

## AD-001: DuckDB is the local warehouse

DuckDB provides a zero-administrator analytical warehouse for development and tests. Every local model must work without Snowflake or an external metadata service.

## AD-002: Decimal arithmetic for financial values

Financial amounts and fees use Python `Decimal` at ingestion and DECIMAL columns in DuckDB. Tests must not use floating-point values for expected financial totals.

## AD-003: Python for application logic and dbt for SQL marts

Python owns generation, file ingestion, validation, reconciliation orchestration and warehouse metadata. dbt owns SQL staging and analytical model definitions.

## AD-004: Prefect is optional

The local pipeline remains callable without Prefect. Prefect wraps actual modular tasks when installed and does not replace pipeline logic.

## AD-005: Snowflake is credential-gated

Cloud connectivity is disabled unless complete credentials and an approved private key are supplied. Missing credentials are an explicit status, not a simulated success.

## AD-006: Synthetic data is isolated from production claims

Generated M-Pesa-style and Kenyan financial records are marked synthetic. Source names, records and dashboards must not imply a Safaricom partnership or real customer data.

## AD-007: Explicit reconciliation outcomes

Ambiguous or mismatched records are never promoted to a successful match. Reconciliation evidence and confidence are persisted for auditability.

## AD-008: Streamlit precedes Metabase

Streamlit is implemented for local resource constraints. Metabase is a documented future BI integration unless a container and dashboard definition are verified.
