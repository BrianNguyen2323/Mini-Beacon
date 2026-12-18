{{ config(severity='warn') }}

select * from {{ ref('fct_invoices') }} where invoice_amount < 0