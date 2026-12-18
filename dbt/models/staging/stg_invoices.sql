with source as (

    select * from {{ source('bronze', 'invoices') }}

),

renamed as (

    select
        trim(invoice_id)                            as invoice_id,
        cast(trim(line_no) as integer)              as line_no,
        trim(vendor_id)                             as vendor_id,
        trim(company_code)                          as company_code,
        cast(trim(invoice_date) as date)            as invoice_date,
        cast(trim(due_date) as date)                as due_date,
        trim(description)                           as description,
        cast(trim(amount) as number(12, 2))         as amount,    
        upper(trim(currency))                       as currency,
        cast(trim(updated_at) as date)              as updated_at,
        _source_file,
        _batch_id,
        _loaded_at
    from source

),
-- One row per invoice line: keep the latest version
-- (handles exact duplicates and corrected re-sends)
deduped as (

    select *
    from renamed
    qualify row_number() over (
        partition by invoice_id, line_no
        order by updated_at desc, _loaded_at desc
    ) = 1

)

select * from deduped