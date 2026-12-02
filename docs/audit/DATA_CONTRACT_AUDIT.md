# Data Contract Audit

The synthetic contract defines required fields, allowed currencies, statuses, positive amount fields and unique transaction IDs. Core validation enforces IDs, positive amounts, non-negative fees, currencies, statuses, timestamps and source systems.

Tests cover valid and invalid records. Additional field handling is permissive: Pandas ingests extra columns and ignores them, which avoids corruption but should be accompanied by explicit schema evolution policy.

Not verified: formal compatibility automation for breaking versus compatible schema versions.
