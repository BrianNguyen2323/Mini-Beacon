with invoices as (
    select * from {{ ref('int_invoice_payments') }}
),

vendors as (
    select * from {{ ref('dim_vendor') }}
),

companies as (
    select * from {{ ref('dim_company_code') }}
)

select
    i.invoice_id,
    i.vendor_id,
    v.vendor_name,
    v.country                              as vendor_country,
    i.company_code,
    c.company_name,
    i.currency,
    i.invoice_date,
    date_trunc('month', i.invoice_date)    as invoice_month,
    i.due_date,
    i.line_count,
    i.invoice_amount,
    i.amount_paid,
    i.open_balance,
    i.payment_status,
    i.first_payment_date,
    i.last_payment_date,
    i.days_to_pay
from invoices i
left join vendors v
    on  i.vendor_id = v.vendor_id
    and i.invoice_date >= v.valid_from
    and (i.invoice_date < v.valid_to or v.valid_to is null)
left join companies c
    on i.company_code = c.company_code