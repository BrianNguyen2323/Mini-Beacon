with versions as (

    select * from {{ ref('stg_vendors') }}

),

scd as (

    select
        vendor_id,
        vendor_name,
        country,
        payment_terms_days,
        case
            when row_number() over (partition by vendor_id order by updated_at) = 1
                then '1900-01-01'::date
            else updated_at
        end as valid_from,
        lead(updated_at) over (partition by vendor_id order by updated_at) as valid_to
    from versions

)

select
    *,
    valid_to is null as is_current
from scd