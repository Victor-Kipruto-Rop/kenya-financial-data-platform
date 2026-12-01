{{ config(materialized='incremental', unique_key='transaction_id') }}

select *
from {{ ref('int_transactions') }}
where validation_status = 'valid'
  and duplicate_rank = 1

{% if is_incremental() %}
  and ingestion_timestamp > (select coalesce(max(ingestion_timestamp), timestamp '1900-01-01') from {{ this }})
{% endif %}
