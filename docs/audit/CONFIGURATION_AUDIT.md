# Configuration Audit

Local defaults permit operation without Snowflake credentials. Startup validation checks the environment name, log level, supported warehouse backend, Prefect API URL, path types, configured Snowflake fields, private-key path, and runtime directory writability. Invalid scalar configuration is rejected before runtime directories are created.

Configuration remains environment-backed and is loaded at module import through `python-dotenv`; it is not a typed Pydantic Settings abstraction. The end-to-end pipeline currently supports DuckDB only. Snowflake loader configuration is optional and requires complete JWT credentials when any Snowflake connection fields are set. `PIPELINE_LOG_LEVEL` is connected to the ingestion logger.

The Metabase database password is injected for the optional Compose profile rather than hardcoded. `.env.example` contains placeholders only, and Git ignores local `.env.*` files except the committed example.
