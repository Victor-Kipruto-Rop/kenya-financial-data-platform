# Reconciliation Audit

Exact transaction/source-reference and time-window composite matching are implemented and unit-tested. Amount and ambiguous-reference tests pass. A dedicated test verifies reversal mismatch classification and confirms that it contributes to the persisted reconciliation run mismatch count.

Currency mismatch is implemented. Reversal detection is classification of a matched pair's statuses, not a separate matching strategy. Duplicate candidates are classified ambiguous. Each non-matched result is persisted as an open exception with an outcome-based severity and an initial event. The lifecycle interface supports audited open, investigating and resolved transitions, including reopening resolved exceptions; resolving records requires notes and does not trigger financial actions. `changed_by` is caller-supplied, not authenticated identity; this event trail is operational evidence, not proof of who performed the action.

Repeated reconciliation creates a new run and appends results; idempotency of reconciliation storage was not independently proven. One-to-many settlement matching, exception assignment, dashboard-based manual review and automated reprocessing remain unimplemented.
