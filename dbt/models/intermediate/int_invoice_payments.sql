with invoices as (

    select * from {{ ref('stg_invoices') }}

),

payments as (

    select * from {{ ref('stg_payments') }}

),

invoice_totals as (
    -- one row per invoice: header fields + summed lines
    select
        invoice_id,
        vendor_id,
        company_code,
        invoice_date,
        due_date,
        currency,
        count(*)     as line_count,
        sum(amount)  as invoice_amount
    from invoices
    group by invoice_id, vendor_id, company_code, invoice_date, due_date, currency

),

payment_totals as (
    -- one row per invoice that has any payment
    select
        invoice_id,
        count(*)           as payment_count,
        sum(amount_paid)   as amount_paid,
        min(payment_date)  as first_payment_date,
        max(payment_date)  as last_payment_date
    from payments
    group by invoice_id

),

joined as (

    select
        i.*,
        coalesce(p.payment_count, 0)     as payment_count,
        coalesce(p.amount_paid, 0)       as amount_paid,
        p.first_payment_date,
        p.last_payment_date
    from invoice_totals i
    left join payment_totals p
        on i.invoice_id = p.invoice_id

),

derived as (

    select
        *,
        invoice_amount - amount_paid as open_balance,

        case
            when payment_count = 0 then 'unpaid'
            when amount_paid > invoice_amount then 'overpaid'
            when invoice_amount = amount_paid then 'paid'
            else 'partial'
        end as payment_status,

        case
            when amount_paid >= invoice_amount then datediff('day', invoice_date, last_payment_date)
        end as days_to_pay

    from joined

)

select * from derived