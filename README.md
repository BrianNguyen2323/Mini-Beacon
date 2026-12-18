# Mini Beacon

A small, end-to-end analytics engineering project: SAP-style finance data flows through a medallion pipeline into tested, governed metrics, and an AI assistant answers questions about that data by calling an MCP server. The assistant chooses which metric to run; the code computes every number.

> **Status:** In progress. See [Project status](#project-status) for what's done.

## Why this project

Built to grasp a better understanding of SAP, SQL, and Python in preparation for interviewing.

## Architecture

<!-- Add architecture diagram (Excalidraw export) and a short walkthrough -->

1. A Python generator creates SAP-like source data as daily JSON batches
2. A Python loader ingests each batch into Snowflake's bronze layer, safely re-runnable
3. dbt transforms the data: bronze → silver (staging) → gold (facts, dimensions, metrics)
4. Dagster orchestrates ingestion and dbt on a schedule, with a sensor for new files
5. An MCP server exposes governed metrics through a read-only role
6. Claude Desktop answers questions by calling the MCP server's tools

## Tech stack

| Tool                    | Purpose                                |
| ----------------------- | -------------------------------------- |
| Python + uv             | Data generation, ingestion, MCP server |
| Snowflake               | Data warehouse                         |
| dbt Core                | Transformations, tests, documentation  |
| sqlfluff                | SQL linting                            |
| Dagster                 | Orchestration                          |
| MCP Python SDK          | Governed metrics server                |
| GitHub Actions + pytest | CI                                     |

## Repository structure

<!-- Will paste in the final folder layout with one-line descriptions -->

## Getting started

### Prerequisites

<!-- Python version, uv, Snowflake account, Claude Desktop -->

### Setup

<!-- Clone, uv sync, copy .env.example to .env, Snowflake setup steps -->

### Running the pipeline

<!-- Commands to generate data, load bronze, run dbt, start Dagster, start the MCP server -->

**_WARNING: The existing data/landing/\*.json files are pregenerated with the Faker seed (0) and injected by hand with intentional dirty lines. Running [generate.py] will overwrite these changes._**

## Source data

<!-- Table list, columns, grain of each table, master vs. transactional -->

### Intentional data quality issues

<!-- List each dirty row injected by the generator and which layer/test handles it -->

#### Invoice dirty rows in [invoices_2026-12-12.json](invoices_2026-12-12.json)

> {"invoice_id": "INV9000001", "line_no": 1, "vendor_id": null, "company_code": "1000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Napkins (case)", "amount": "85.00", "currency": "USD", "updated_at": "2026-12-12"}
> {"invoice_id": "INV9000002", "line_no": 1, "vendor_id": "V000001", "company_code": "1000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Delivery fee", "amount": "-45.00", "currency": "USD", "updated_at": "2026-12-12"}
> {"invoice_id": "INV9000003", "line_no": 1, "vendor_id": "V999999", "company_code": "1000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Trash liners (case)", "amount": "310.00", "currency": "USD", "updated_at": "2026-12-12"}
> {"invoice_id": "INV9000004", "line_no": 1, "vendor_id": "V000002", "company_code": "9000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Straws (case)", "amount": "120.00", "currency": "USD", "updated_at": "2026-12-12"}
> {"invoice_id": "INV9000005", "line_no": 1, "vendor_id": "V000002", "company_code": "1000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Coffee beans (case)", "amount": "640.00", "currency": "EUR", "updated_at": "2026-12-12"}
> {"invoice_id": "INV9000006", "line_no": 1, "vendor_id": "V000003", "company_code": "1000", "invoice_date": "2026-12-12", "due_date": "2026-11-30", "description": "HVAC maintenance", "amount": "900.00", "currency": "USD", "updated_at": "2026-12-12"}
> {"invoice_id": "INV9000008", "line_no": 1, "vendor_id": "V000002", "company_code": "2000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Paper cups (case)", "amount": "100.00", "currency": "EUR", "updated_at": "2026-12-12"}

- ### Duplicate line in [invoices_2026-12-12.json](invoices_2026-12-12.json)
    > {"invoice_id": "INV0000013", "line_no": 1, "vendor_id": "V000051", "company_code": "5000", "invoice_date": "2026-12-12", "due_date": "2027-01-11", "description": "Cooking oil (35 lb jug)", "amount": "827.67", "currency": "JPY", "updated_at": "2026-12-12"}

---

#### Invoice dirty rows in [invoices_2026-12-13.json](invoices_2026-12-13.json)

> {"invoice_id": "INV9000007", "line_no": 1, "vendor_id": "V000003", "company_code": "3000", "invoice_date": "2026-12-11", "due_date": "2027-01-10", "description": "Fuel surcharge", "amount": "22.50", "currency": "CAD", "updated_at": "2026-12-11"}

---

#### Invoice dirty row from [invoices_initial.json](invoices_initial.json) and placed into [invoices_2026-12-13.json](invoices_2026-12-13.json) - has changed amount and updated_at date

> {"invoice_id": "INV0000001", "line_no": 1, "vendor_id": "V000100", "company_code": "2000", "invoice_date": "2026-10-13", "due_date": "2026-10-13", "description": "HVAC maintenance", "amount": "200.15", "currency": "EUR", "updated_at": "2026-12-13"}

---

#### Vendors dirty row in [vendors_2026-12-12.json](vendors_2026-12-12.json) has line from [vendors_initial.json](vendors_initial.json) with changed country and updated_at date

> {"vendor_id": "V000001", "vendor_name": "<same name as in your initial file>", "vendor_country": "DE", "vendor_payment_terms_days": 60, "vendor_updated_at": "2026-12-12"}

---

#### Payments dirty row in [payments_2026-12-13.json](payments_12-13.json)

> {"payment_id": "PAY9000001", "invoice_id": "INV9000008", "payment_date": "2026-12-13", "amount_paid": "150.00", "currency": "EUR"}
> {"payment_id": "PAY9000002", "invoice_id": "INV9999999", "payment_date": "2026-12-13", "amount_paid": "75.00", "currency": "USD"}
> {"payment_id": "PAY9000003", "invoice_id": "INV9000009", "payment_date": "2026-12-13", "amount_paid": "180.00", "currency": "USD"}
> {"payment_id": "PAY9000004", "invoice_id": "INV9000007", "payment_date": "2026-12-13", "amount_paid": "-20.00", "currency": "CAD"}

---

## Data model

![dbt lineage graph](docs/images/dbt_lineage.png)

### Gold layer

Gold tables live in `MINI_BEACON.GOLD` and are the only tables the MCP server can read.

| Model              | Grain                                   | Purpose                                                                                      |
| ------------------ | --------------------------------------- | -------------------------------------------------------------------------------------------- |
| `dim_company_code` | One row per company code                | Legal entities and the currency each reports in                                              |
| `dim_vendor`       | One row per vendor version (SCD Type 2) | Vendor details over time, so invoices match the vendor as it was on the invoice date         |
| `fct_invoices`     | One row per invoice                     | Billed and paid amounts, payment status and timing, enriched with vendor and company details |

#### Key columns

**`dim_vendor`**

- `vendor_id`: vendor identifier; repeats once per version
- `valid_from`: date this version took effect (the first version starts at 1900-01-01 so older invoices still match)
- `valid_to`: date the next version took effect; null for the current version
- `is_current`: true for the vendor's current version

**`fct_invoices`**

- `invoice_id`: unique invoice identifier
- `vendor_name`, `vendor_country`: vendor details as of the invoice date (as-of join to `dim_vendor`)
- `invoice_amount`: sum of the invoice's lines
- `amount_paid`: sum of payments applied to the invoice
- `open_balance`: invoice amount minus amount paid
- `payment_status`: `unpaid`, `partial`, `paid` or `overpaid`
- `days_to_pay`: days from invoice date to final payment, for fully paid invoices only
- `invoice_month`: month of the invoice date, used for time-based metrics

#### How the layers connect

Bronze (raw loads) → Silver (`stg_*` cleans and dedups each source; `int_invoice_payments` aggregates lines and payments to one row per invoice before joining, to avoid fan-out) → Gold (dimensions and the invoice fact).

## Metrics

<!-- Each metric: name, definition, allowed groupings and filters -->

## MCP server

<!-- Tools exposed, safety rules (allowlist, bind parameters, read-only role, row caps, audit log), example questions -->

## Data quality and testing

<!-- dbt tests, pytest coverage, sqlfluff -->

## Engineering practices

<!-- Table mapping repo habits to SOC 2 ideas: PR reviews, least privilege, secrets handling, audit logging, processing integrity -->

## Build vs. buy

<!-- Where managed tools like Fivetran or Boomi would fit, and why this project uses custom Python ingestion -->

## Design decisions

Key decisions and their trade-offs are recorded in [DECISIONS.md](DECISIONS.md).

## Project status

- [x] Phase 0: Data design and generator
- [x] Phase 1: Python ingestion into bronze
- [x] Phase 2: dbt medallion models, tests and docs
- [ ] Phase 3: Dagster orchestration
- [ ] Phase 4: MCP server with governed metrics
- [ ] Phase 5: CI and engineering practices

## What I'd do next

<!-- Future improvements and stretch goals -->
