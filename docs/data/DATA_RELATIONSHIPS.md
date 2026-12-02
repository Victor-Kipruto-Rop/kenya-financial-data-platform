# Data Relationships

- `canonical.customer_id` -> `customers.customer_id`
- `canonical.merchant_id` -> `merchants.merchant_id`
- `bank.original_transaction_reference` -> `canonical.transaction_reference`
- `merchant_payment.transaction_reference` -> `canonical.transaction_reference`
- `reversal.original_transaction_id` -> `canonical.transaction_id`
- `settlement.merchant_id` -> `merchants.merchant_id`
- `settlement.merchant_id` aggregates eligible merchant payments
- `exception.transaction_reference` -> `canonical.transaction_reference`

Not every canonical event appears in every source. Coverage is controlled by source-specific distributions. Reversals never replace original canonical records.
