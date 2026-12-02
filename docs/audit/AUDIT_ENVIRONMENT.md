# Audit Environment

| Item | Verified state |
|---|---|
| OS | Linux Rop 7.0.0-44-generic, x86_64 |
| Python | 3.14.4 |
| Virtual environment | `.venv` |
| Memory/disk | 12 GiB RAM; 233 GiB disk, 40 GiB free |
| Git | Branch `main`; no merge state; existing deleted planning documents and project edits preserved |
| Docker | 29.10.1 |
| Compose | v5.8.1 |
| DuckDB | 2.0.1 |
| dbt | Core 1.12.7, dbt-duckdb 1.11.1 |
| Prefect | 3.9.6 |
| Snowflake | Not configured; connector not installed |
| Metabase | Container image available and services started; dashboard definitions were not configured |

Evidence: [environment versions](evidence/environment/verified_versions.txt).
