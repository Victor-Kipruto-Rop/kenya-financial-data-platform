# Data Generation Plan

| Profile | Canonical transactions |
|---|---:|
| Development | 1,000 |
| Functional testing | 10,000 |
| Integration testing | 100,000 |
| Performance testing | 1,000,000 |

Customer and merchant counts scale with, but are not identical to, canonical volume. Bank coverage is approximately 72% in the current engine. Merchant payment coverage is approximately 85% with an additional random source-coverage gate. Reversal and reconciliation exception distributions are configurable by profile. Settlement rows aggregate eligible merchant payments by merchant and date.
