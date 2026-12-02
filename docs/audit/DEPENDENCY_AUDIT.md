# Dependency Audit

| Technology | Evidence | Result |
|---|---|---|
| Python | 3.14.4 runtime | VERIFIED |
| DuckDB | 2.0.1, 24 tests and direct SQL pass | VERIFIED |
| Pandas/PyArrow | 3.1.2/26.0.1, CSV/JSON/JSONL/Parquet ingestion pass | VERIFIED |
| Pandera | 0.36.0 installed; adapter corrected to Decimal types | IMPLEMENTED |
| dbt | Core/adapter connected and 5 models plus 6 tests pass | VERIFIED |
| Prefect | 3.9.6 installed; plain full-pipeline function passed; Prefect server/schedule execution not demonstrated | PARTIAL |
| pytest | 24/24 tests pass | VERIFIED |
| Ruff | 0.17.6, all repository lint checks pass | VERIFIED |
| Snowflake | Package not installed and credentials absent | BLOCKED |
| Streamlit | Dashboard container healthy | VERIFIED for connectivity only |

`pip-audit -r requirements.txt`: no known vulnerabilities found.

Polars and Pandas are not declared dependencies. Polars is not used. Polars was not installed.
