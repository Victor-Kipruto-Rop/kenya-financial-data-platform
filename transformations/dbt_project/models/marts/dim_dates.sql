select
    cast(strftime(transaction_timestamp, '%Y%m%d') as integer) as date_key,
    cast(transaction_timestamp as date) as full_date,
    year(transaction_timestamp) as year,
    month(transaction_timestamp) as month,
    day(transaction_timestamp) as day,
    dayname(transaction_timestamp) as day_name
from {{ ref('int_transactions') }}
group by 1, 2, 3, 4, 5, 6
