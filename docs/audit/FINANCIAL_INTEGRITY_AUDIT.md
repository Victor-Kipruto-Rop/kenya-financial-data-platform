# Financial Integrity Audit

Money is stored in DuckDB DECIMAL(18,2), reconciliation uses `Decimal`, and gold totals use DECIMAL(38,2). Synthetic generation was corrected from binary float arithmetic to exact Decimal/cents.

The latest suite passes 108 collected tests at 100% source statement coverage. Dedicated validation cases reject amount and fee values with more than two decimal places and malformed currency codes. Reconciliation tests assert that a completed-versus-reversed source pair is classified as a reversal mismatch and included in the run mismatch count. The independent 1000-record acceptance calculation also passed.

This does not prove real-world financial accuracy. Large-value limits, rounding policy at aggregation boundaries, reversal ledger accounting, settlement allocation, and million-row monetary reconciliation still lack independent sign-off.
