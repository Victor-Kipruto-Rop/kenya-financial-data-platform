# Data Quality Audit

Data quality records persist in `audit.data_quality_results` and include threshold, actual value, pass state, counts and run ID. Invalid ingestion records are quarantined.

`scripts/quality_scorecard.py` reports observed completeness, validity, uniqueness, consistency and accuracy-proxy dimensions plus ingestion freshness. Missing dimensions are returned as unavailable, not treated as passing; the aggregate equally averages available dimensions and reports dimension coverage. Accuracy proxies over synthetic data do not establish real-world financial accuracy. Use `make quality-scorecard` for the default warehouse or pass `--dataset` and `--output` to scope and persist a report.

The quality system does not verify that a downstream stage refuses publication when a quality threshold fails. It marks a quality failure in audit history, but orchestration may continue. Completeness, uniqueness, consistency and accuracy-proxy instrumentation still needs to be added to producers before those scorecard dimensions can be scored.
