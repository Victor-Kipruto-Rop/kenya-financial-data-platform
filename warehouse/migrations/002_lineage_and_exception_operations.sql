-- Migration 002: Data lineage and reconciliation exception lifecycle
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS metadata;

CREATE TABLE IF NOT EXISTS audit.reconciliation_exceptions (
    exception_id VARCHAR PRIMARY KEY,
    reconciliation_run_id VARCHAR,
    exception_type VARCHAR,
    status VARCHAR,
    severity VARCHAR,
    source_a_id VARCHAR,
    source_b_id VARCHAR,
    assigned_to VARCHAR,
    resolution_notes VARCHAR,
    detected_at TIMESTAMP,
    resolved_at TIMESTAMP
);

ALTER TABLE bronze.ingestion_runs ADD COLUMN IF NOT EXISTS pipeline_run_id VARCHAR;

CREATE TABLE IF NOT EXISTS metadata.data_lineage (
    lineage_id VARCHAR PRIMARY KEY,
    pipeline_run_id VARCHAR,
    source_dataset VARCHAR,
    source_record_id VARCHAR,
    bronze_record_id VARCHAR,
    silver_record_id VARCHAR,
    gold_record_id VARCHAR,
    schema_version VARCHAR,
    recorded_at TIMESTAMP
);
