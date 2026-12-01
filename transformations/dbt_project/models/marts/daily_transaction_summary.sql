select
    cast(transaction_timestamp as date) as transaction_date,
    currency,
    transaction_status,
    count(*) as transaction_count,
    cast(sum(amount) as decimal(38,2)) as transaction_volume,
    cast(sum(fee) as decimal(38,2)) as total_fees
from {{ ref('int_transactions') }}
where validation_status = 'valid'
  and duplicate_rank = 1
group by 1, 2, 3
