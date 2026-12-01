# Technology Decisions

- DuckDB provides lightweight local analytics.
- DECIMAL prevents binary floating-point monetary storage and arithmetic.
- Pandas and PyArrow support bounded local CSV, JSON, and Parquet processing.
- dbt-duckdb provides SQL lineage and tests.
- Prefect supplies retries and workflow metadata.
- Streamlit provides a lightweight operational interface.
- Snowflake remains optional until credentials are available.
