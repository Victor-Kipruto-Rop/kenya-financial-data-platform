with staged as (
    select * from {{ ref('stg_transactions') }}
),

validated as (
    select *,
           row_number() over (
               partition by transaction_id
               order by ingestion_timestamp, source_filename
           ) as duplicate_rank,
           case
               when transaction_id is null then 'invalid'
               when amount <= 0 then 'invalid'
               when fee < 0 then 'invalid'
               when currency is null or currency = '' then 'invalid'
               when transaction_status not in ('completed', 'failed', 'reversed', 'pending') then 'invalid'
               when transaction_timestamp is null then 'invalid'
               else 'valid'
           end as validation_status
    from staged
)

select * from validated
