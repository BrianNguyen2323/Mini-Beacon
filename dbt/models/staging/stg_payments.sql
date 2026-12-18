with source as (

    select * from {{ source('bronze', 'payments') }}

),

renamed as (

    select
        trim(payment_id)                            as payment_id,
        trim(invoice_id)                            as invoice_id,
        cast(trim(payment_date) as date)            as payment_date,
        cast(trim(amount_paid) as number(12, 2))    as amount_paid,
        upper(trim(currency))                       as currency,
        _source_file,
        _batch_id,
        _loaded_at
    from source
),

deduped as (

    select *
    from renamed
    qualify row_number() over (
        partition by payment_id
        order by _loaded_at desc
    ) = 1
)

select * from deduped