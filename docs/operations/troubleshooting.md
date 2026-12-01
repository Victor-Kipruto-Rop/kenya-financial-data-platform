# Troubleshooting

- Verify supported file suffixes and `data/raw/` placement.
- Run dbt from `transformations/dbt_project/` with `--profiles-dir .`.
- Run the pipeline before opening the dashboard.
- Duplicate IDs or source checksums are intentionally idempotent.
- Snowflake status remains unavailable until credentials are configured.
