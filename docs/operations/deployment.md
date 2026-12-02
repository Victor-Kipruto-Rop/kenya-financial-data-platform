# Deployment

```bash
docker compose build
docker compose up
```

Named volumes persist warehouse and data content. Supply Snowflake secrets through environment variables or secret mounts, never container layers or source control.

The optional `analytics` profile requires `METABASE_DB_PASSWORD` to be set in the environment. The Compose file intentionally has no shared/default database password. Do not use the example's blank value for the analytics profile.

Application warehouse connections are serialized with a per-database advisory lock. Use `make dbt-run` and `make dbt-test` so dbt cooperates with the same lock; do not run dbt directly against the live DuckDB file concurrently with a pipeline or dashboard workload.

Dashboard, Metabase and Prometheus ports bind to `127.0.0.1` by default. For remote access, put them behind an authenticated TLS reverse proxy and explicitly configure network exposure.
