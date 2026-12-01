# Recovery

1. Inspect ingestion runs and rejected records.
2. Correct or replace the source file.
3. Re-run ingestion with a new run ID.
4. Re-run silver and gold refresh.
5. Re-run dbt build.
6. Verify counts and totals across stages.
