# Warehouse Audit

Initialization creates bronze, silver, gold, raw, analytics, audit, operations and metadata schemas. Migration checksums prevent silent application of changed migrations.

Docker restart and an isolated restore copy preserved row counts. The restore test read 1507 bronze rows and 1507 gold rows.

DuckDB is not an atomic multi-user write warehouse. Concurrent dbt and pipeline access produced a lock conflict. Platform `Warehouse.connect()` calls, warehouse health checks, and Makefile dbt targets now use a cooperative per-database process lock. Direct DuckDB/dbt clients that bypass the lock remain capable of conflicting; a production design must serialize or isolate all writers.
