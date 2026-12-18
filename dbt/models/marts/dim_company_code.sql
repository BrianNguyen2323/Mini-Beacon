with company_codes as (

    select * from {{ ref('stg_company_codes') }}

)

select
    company_code,
    company_name,
    currency_code
from company_codes