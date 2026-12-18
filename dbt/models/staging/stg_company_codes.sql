with source as (

    select * from {{ source('bronze', 'company_codes') }}

),

renamed as (

    select
        trim(company_code)   as company_code,
        trim(company_name)   as company_name,
        upper(trim(currency)) as currency_code,
        _source_file,
        _batch_id,
        _loaded_at
    from source

)

select * from renamed