# Data Dictionary

## Canonical Transaction

| Field | Type | Rule |
|---|---|---|
| transaction_id | string | unique synthetic ID |
| transaction_reference | string | cross-source reference |
| customer_id | string | foreign key to customers |
| merchant_id | string | foreign key to merchants |
| transaction_type | string | supported transaction type |
| amount | decimal serialization | positive except traceable negative anomalies |
| currency | string | KES or USD |
| transaction_status | string | supported status |
| transaction_timestamp | ISO-8601 string | generated event timestamp |
| source_system | string | source simulator name |

## Reversal

Reversal records have a separate primary key and reference an original transaction. They do not replace the original event.
