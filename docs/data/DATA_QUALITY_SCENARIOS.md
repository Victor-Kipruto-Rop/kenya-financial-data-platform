# Data Quality Scenarios

| Scenario | Dataset | Injection | Expected result |
|---|---|---|---|
| Clean | all | profile clean | PASS where required fields are valid |
| Missing transaction ID | canonical | realistic/anomaly profile | rejected by ingestion |
| Negative amount | canonical | anomaly profile | rejected by ingestion |
| Invalid timestamp | canonical | anomaly profile | rejected by ingestion |
| Invalid status | canonical | anomaly profile | rejected by ingestion |
| Bank amount mismatch | bank | controlled discrepancy | reconciliation amount mismatch |
| Missing bank record | canonical/bank | coverage sampling | unmatched canonical/source B outcome |
| Missing merchant record | canonical/merchant | coverage sampling | unmatched canonical/source B outcome |
| Reversal | reversal | linked 2% source event | separate reversal, original remains |
| Settlement discrepancy | settlement | aggregate and status rules | traceable settlement exception |

All anomaly records retain original deterministic references and machine-readable manifest/accountability information.
