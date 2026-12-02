# Dataset Validation Report

Validation is performed independently after generation. It verifies the manifest checksums, canonical row count, transaction primary-key completeness/uniqueness, file readability and manifest status.

Clean-profile 1,000-record validation was executed with Parquet output and passed in the 2026-12-02 workspace verification. Anomaly-rich profiles may intentionally fail primary-key or financial validation and must be reported as expected anomalies, not silently repaired.
