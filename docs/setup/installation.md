# Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m pip install faker pyarrow pytest pytest-cov
```

Optional components:

```bash
python -m pip install dbt-core dbt-duckdb prefect streamlit pandera
python -m pip install snowflake-connector-python dbt-snowflake
```
