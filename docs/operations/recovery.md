# Recovery

## Create and restore a verified local snapshot

Use a backup destination outside the active database directory. The command checkpoints the database, takes advisory locks shared with application connections, verifies the copied DuckDB file, then atomically publishes it with owner-only permissions.

```bash
make backup BACKUP_PATH=/secure/backups/financial.duckdb
```

Restore into a separate test or recovery path first; do not overwrite a live database:

```bash
.venv/bin/python scripts/warehouse_backup.py restore \
  --backup-path /secure/backups/financial.duckdb \
  --db-path /secure/recovery/financial-restored.duckdb
```

Verify the restored copy before cutover:

```bash
.venv/bin/python scripts/check_warehouse.py \
  --db-path /secure/recovery/financial-restored.duckdb
```

Keep backups encrypted at rest and test restoration regularly. This local tool does not provide off-host replication or an RPO/RTO guarantee.

1. Inspect ingestion runs and rejected records.
2. Correct or replace the source file.
3. Re-run ingestion with a new run ID.
4. Re-run silver and gold refresh.
5. Re-run dbt build.
6. Verify counts and totals across stages.
