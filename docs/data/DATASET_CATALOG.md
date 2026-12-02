# Dataset Catalog

| Dataset | Purpose | Primary key | Typical relationship |
|---|---|---|---|
| customers | Synthetic customer entities | customer_id | one to many canonical transactions |
| merchants | Synthetic merchant entities | merchant_id | one to many canonical and settlement records |
| canonical transactions | Mobile-money-style financial events | transaction_id | maps to customer, merchant and source representations |
| bank transactions | Bank posting representations | bank_transaction_id | references original transaction reference |
| merchant payments | Merchant-side sale/payment records | merchant_payment_id | references canonical transaction reference |
| reversals | Independent reversal events | reversal_id | references original transaction ID/reference |
| settlements | Merchant settlement totals | settlement_id | aggregates eligible merchant payments |
| reconciliation exceptions | Traceable discrepancy records | exception_id | references a canonical transaction reference |
