# Deployment Audit

Dockerfile build and Compose configuration pass. Pipeline and dashboard containers start and remain healthy after restart. Named volumes persist data.

The pipeline container's `tail -f /dev/null` keeps it running after pipeline completion, which may conceal one-shot pipeline completion status in container health.

Metabase no longer has a hardcoded database password. Set `METABASE_DB_PASSWORD` explicitly before enabling the `analytics` profile; the default blank setting is intentionally not a usable credential.
