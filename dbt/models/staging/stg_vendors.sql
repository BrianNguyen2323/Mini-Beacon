with source as (

    select * from {{ source('bronze', 'vendors') }}

),

renamed as (

    select
        trim(vendor_id)                                     as vendor_id,
        trim(vendor_name)                                   as vendor_name,
        upper(trim(vendor_country))                         as country,
        cast(trim(vendor_payment_terms_days) as integer)    as payment_terms_days,
        cast(trim(vendor_updated_at) as date)               as updated_at,
        _source_file,
        _batch_id,
        _loaded_at
    from source

),
-- cleaning up exact duplicates in rows (keeps the dirty vendor line with some matching data)
-- places the matching vendor_ids and updated dates together with descending load dates 
deduped as (

    select *
    from renamed
    qualify row_number() over (
        partition by vendor_id, updated_at
        order by _loaded_at desc
    ) = 1

)

select * from deduped