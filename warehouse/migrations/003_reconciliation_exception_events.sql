CREATE TABLE IF NOT EXISTS audit.reconciliation_exception_events (
    event_id VARCHAR PRIMARY KEY,
    exception_id VARCHAR NOT NULL,
    previous_status VARCHAR,
    new_status VARCHAR NOT NULL,
    changed_by VARCHAR NOT NULL,
    notes VARCHAR NOT NULL,
    changed_at TIMESTAMP NOT NULL
);
