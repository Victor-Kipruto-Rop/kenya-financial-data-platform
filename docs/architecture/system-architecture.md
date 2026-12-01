# System Architecture

Synthetic CSV, JSON, JSONL, and Parquet files enter the local pipeline. Python discovery and batch readers preserve source lineage, validate records, detect duplicates, and write original payloads to bronze DuckDB tables. Rejected records remain auditable.

Silver contains standardized and validation-classified records. Gold contains fact, dimension, and daily aggregate datasets. Prefect optionally coordinates tasks; dbt owns SQL staging, intermediate, and mart dependencies. Streamlit reads DuckDB gold data. Snowflake is an optional credential-gated warehouse integration.
