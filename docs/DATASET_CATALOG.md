# Dataset Catalog

| Dataset | Key | Description |
|---|---|---|
| canonical transactions | transaction_id | Mobile-money-style synthetic financial events |
| customers | customer_id | Synthetic Kenyan customer entities |
| merchants | merchant_id | Synthetic merchant entities |
| reversals | reversal_id | Separate reversal events linked to originals |

Canonical transaction types include customer payment, merchant payment, paybill, buy goods, transfer, deposit, withdrawal and reversal. Supported statuses include SUCCESS, FAILED, PENDING, REVERSED and CANCELLED. Currency is KES by default.
