CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS operations;
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS metadata;

CREATE TABLE IF NOT EXISTS metadata.schema_migrations (
    migration_name VARCHAR PRIMARY KEY,
    applied_at TIMESTAMP,
    checksum VARCHAR
);

CREATE TABLE IF NOT EXISTS operations.source_files (
    file_checksum VARCHAR PRIMARY KEY,
    source_filename VARCHAR,
    source_format VARCHAR,
    file_size_bytes BIGINT,
    first_seen_at TIMESTAMP,
    last_ingestion_run_id VARCHAR
);

CREATE TABLE IF NOT EXISTS metadata.source_contracts (
    contract_name VARCHAR,
    contract_version VARCHAR,
    schema_definition VARCHAR,
    effective_at TIMESTAMP,
    PRIMARY KEY (contract_name, contract_version)
);

CREATE TABLE IF NOT EXISTS audit.data_quality_results (
    quality_run_id VARCHAR,
    pipeline_run_id VARCHAR,
    boundary VARCHAR,
    dataset_name VARCHAR,
    check_name VARCHAR,
    dimension VARCHAR,
    threshold DECIMAL(9,6),
    actual_value DECIMAL(9,6),
    passed BOOLEAN,
    records_evaluated BIGINT,
    records_failed BIGINT,
    evaluated_at TIMESTAMP,
    details VARCHAR
);

CREATE TABLE IF NOT EXISTS audit.reconciliation_runs (
    reconciliation_run_id VARCHAR PRIMARY KEY,
    source_a VARCHAR,
    source_b VARCHAR,
    strategy VARCHAR,
    status VARCHAR,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    matched_count BIGINT,
    unmatched_source_a BIGINT,
    unmatched_source_b BIGINT,
    mismatch_count BIGINT,
    ambiguous_count BIGINT
);

CREATE TABLE IF NOT EXISTS audit.reconciliation_results (
    reconciliation_run_id VARCHAR,
    source_a_id VARCHAR,
    source_b_id VARCHAR,
    matching_strategy VARCHAR,
    match_confidence DECIMAL(9,6),
    outcome VARCHAR,
    difference_amount DECIMAL(18,2),
    currency VARCHAR,
    processing_timestamp TIMESTAMP,
    explanation VARCHAR
);

CREATE TABLE IF NOT EXISTS operations.pipeline_runs (
    run_id VARCHAR PRIMARY KEY,
    flow_name VARCHAR,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR,
    source_files BIGINT,
    rows_discovered BIGINT,
    rows_ingested BIGINT,
    rows_rejected BIGINT,
    rows_duplicate BIGINT,
    error_message VARCHAR
);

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

CREATE TABLE IF NOT EXISTS bronze.transactions (
    transaction_id VARCHAR PRIMARY KEY,
    transaction_type VARCHAR,
    sender VARCHAR,
    receiver VARCHAR,
    amount DECIMAL(18,2),
    fee DECIMAL(18,2),
    currency VARCHAR,
    transaction_status VARCHAR,
    transaction_timestamp TIMESTAMP,
    source_system VARCHAR,
    ingestion_timestamp TIMESTAMP,
    source_filename VARCHAR,
    raw_source_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS bronze.rejected_transactions (
    rejection_id VARCHAR PRIMARY KEY,
    source_filename VARCHAR,
    pipeline_run_id VARCHAR,
    rejection_reason VARCHAR,
    rejection_timestamp TIMESTAMP,
    raw_source_payload VARCHAR
);

CREATE TABLE IF NOT EXISTS bronze.ingestion_runs (
    run_id VARCHAR PRIMARY KEY,
    pipeline_run_id VARCHAR,
    source_filename VARCHAR,
    source_format VARCHAR,
    rows_discovered BIGINT,
    rows_ingested BIGINT,
    rows_rejected BIGINT,
    rows_duplicate BIGINT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR
);

CREATE TABLE IF NOT EXISTS silver.transactions (
    transaction_id VARCHAR PRIMARY KEY,
    transaction_type VARCHAR,
    sender VARCHAR,
    receiver VARCHAR,
    amount DECIMAL(18,2),
    fee DECIMAL(18,2),
    currency VARCHAR,
    transaction_status VARCHAR,
    transaction_timestamp TIMESTAMP,
    source_system VARCHAR,
    ingestion_timestamp TIMESTAMP,
    source_filename VARCHAR,
    raw_source_payload VARCHAR,
    is_duplicate BOOLEAN,
    validation_status VARCHAR
);

CREATE TABLE IF NOT EXISTS gold.fact_transactions AS
SELECT
    transaction_id,
    transaction_type,
    sender,
    receiver,
    amount,
    fee,
    currency,
    transaction_status,
    transaction_timestamp,
    source_system,
    ingestion_timestamp,
    source_filename
FROM silver.transactions
WHERE 1 = 0;

CREATE TABLE IF NOT EXISTS gold.dim_transaction_types (
    transaction_type VARCHAR PRIMARY KEY,
    transaction_category VARCHAR
);

CREATE TABLE IF NOT EXISTS gold.dim_source_systems (
    source_system VARCHAR PRIMARY KEY,
    system_description VARCHAR
);

CREATE TABLE IF NOT EXISTS gold.dim_dates (
    date_key INTEGER PRIMARY KEY,
    full_date DATE,
    year INTEGER,
    month INTEGER,
    day INTEGER,
    day_name VARCHAR
);

CREATE TABLE IF NOT EXISTS gold.daily_transaction_summary (
    transaction_date DATE,
    currency VARCHAR,
    transaction_status VARCHAR,
    transaction_count BIGINT,
    transaction_volume DECIMAL(38,2),
    total_fees DECIMAL(38,2),
    PRIMARY KEY (transaction_date, currency, transaction_status)
);

