with source as (
    select * from {{ source('bronze', 'transactions') }}
),

normalized as (
    select
        cast(transaction_id as varchar) as transaction_id,
        lower(trim(transaction_type)) as transaction_type,
        sender,
        receiver,
        cast(amount as decimal(18,2)) as amount,
        cast(fee as decimal(18,2)) as fee,
        upper(trim(currency)) as currency,
        lower(trim(transaction_status)) as transaction_status,
        cast(transaction_timestamp as timestamp) as transaction_timestamp,
        source_system,
        ingestion_timestamp,
        source_filename,
        raw_source_payload
    from source
)

select * from normalized
