# Mini Beacon

A small, end-to-end analytics engineering project: SAP-style finance data flows through a medallion pipeline into tested, governed metrics, and an AI assistant answers questions about that data by calling an MCP server. The assistant chooses which metric to run; the code computes every number.

> **Status:** MVP complete. Ingestion, dbt bronze/silver/gold models with tests, and the MCP server all work end to end. Dagster orchestration and CI are next. See [Project status](#project-status).

## Why this project

AI assistants are increasingly used to answer business questions directly from company data, but language models can miscalculate or invent numbers. This project explores a safer design: business metrics are defined once, built on tested models, and served through a controlled interface, so the AI can only ask for approved metrics and never writes SQL or does the math itself.

I built it to get hands-on with the full analytics engineering stack (Python ingestion, Snowflake, dbt, dimensional modeling and MCP) on data shaped like SAP accounts payable: vendors, company codes, invoices and payments.

## Architecture

![dbt lineage graph](docs/images/dbt_lineage.png)

1. A Python generator creates SAP-like source data as daily JSON Lines batches
2. A Python loader ingests each new batch into Snowflake's `BRONZE` schema. A load log plus transactions make reruns safe: files already loaded are skipped
3. dbt transforms the data: bronze → silver (staging and intermediate models) → gold (dimensions and an invoice fact table), with tests at each layer
4. An MCP server exposes a fixed set of governed metrics over the gold layer through a read-only Snowflake user
5. Claude Desktop answers questions by calling the MCP server's tools

Orchestration with Dagster is planned; see [What I'd do next](#what-id-do-next).

## Tech stack

| Tool                                | Purpose                                                                     |
| ----------------------------------- | --------------------------------------------------------------------------- |
| Python 3.12 + uv                    | Data generation, ingestion, MCP server; dependencies locked in `uv.lock`    |
| Snowflake                           | Data warehouse (`MINI_BEACON` database: `BRONZE`, `SILVER`, `GOLD` schemas) |
| dbt Core + dbt-snowflake            | Transformations, tests, documentation                                       |
| MCP Python SDK (pinned `mcp<2`)     | Governed metrics server                                                     |
| Claude Desktop                      | MCP client for asking questions                                             |
| Dagster (planned)                   | Orchestration of the loader and dbt                                         |
| GitHub Actions + sqlfluff (planned) | CI and SQL linting                                                          |

## Repository structure

```
mini-beacon/
  generator/generate.py     # Faker-based SAP-like data generator (seed 0)
  data/landing/             # landing files, one folder per source table (.jsonl)
    company_codes/
    vendors/
    invoices/
    payments/
  ingestion/
    config.py               # table and column definitions for bronze
    db.py                   # Snowflake connection, table creation, inserts, load log
    load_bronze.py          # loads new landing files into BRONZE
  dbt/
    models/staging/         # stg_* models: clean, cast, dedup each source
    models/intermediate/    # int_invoice_payments: invoice-level billed vs paid
    models/marts/           # gold: dim_company_code, dim_vendor, fct_invoices
    macros/                 # generate_schema_name: builds marts into GOLD
    tests/                  # singular tests
    profiles.yml            # connection via environment variables (no secrets)
  mcp_server/server.py      # governed metrics MCP server
  docs/images/              # screenshots
  DECISIONS.md              # design decisions and trade-offs
  .env.example              # required environment variable names
```

## Getting started

### Prerequisites

- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- A Snowflake account (the free trial works)
- `openssl` (included with Git Bash on Windows) to create key pairs
- Claude Desktop, to query the MCP server

### Setup

1. Clone the repo and run `uv sync`
2. In Snowflake, create the `MINI_BEACON` database with `BRONZE`, `SILVER` and `GOLD` schemas, an XSMALL warehouse with auto-suspend, and two roles:
    - `TRANSFORMER`: read/write on all three schemas (loader and dbt)
    - `METRICS_READER`: read-only on `GOLD` (MCP server)
3. Create two service users with RSA key-pair authentication (`TYPE = SERVICE`, no passwords): `MINI_BEACON_LOADER` with `TRANSFORMER`, and `MINI_BEACON_MCP` with `METRICS_READER`
4. Copy `.env.example` to `.env` and fill in your account identifier, users and private key paths. Keep private keys outside the repo

### Running the pipeline

```powershell
# Load new landing files into BRONZE (safe to rerun)
uv run ingestion/load_bronze.py

# Build and test all dbt models
cd dbt
uv run --env-file ../.env dbt build

# Browse documentation and lineage
uv run --env-file ../.env dbt docs generate
uv run --env-file ../.env dbt docs serve
```

To use the MCP server, add it to Claude Desktop (**Settings → Developer → Edit Config**):

```json
{
    "mcpServers": {
        "mini-beacon": {
            "command": "uv",
            "args": [
                "run",
                "--directory",
                "<path to repo>",
                "mcp_server/server.py"
            ]
        }
    }
}
```

**_WARNING: The files in `data/landing/` were generated with Faker seed 0 and then edited by hand to add intentional dirty rows. Running `generator/generate.py` will overwrite those edits._**

## Source data

| Table           | Type          | Grain                      | Notes                                               |
| --------------- | ------------- | -------------------------- | --------------------------------------------------- |
| `company_codes` | Master data   | One row per company code   | 5 legal entities, each with one reporting currency  |
| `vendors`       | Master data   | One row per vendor version | 100 vendors; changed vendors arrive as new versions |
| `invoices`      | Transactional | One row per invoice line   | Header fields repeat on every line                  |
| `payments`      | Transactional | One row per payment        | Links to an invoice, not to a specific line         |

Files arrive as an initial load (`*_initial.jsonl`) plus daily batches (Dec 10–14, 2026), simulating a source system's daily extracts.

### Intentional data quality issues

These rows were added by hand to prove the pipeline handles bad data. Each is either cleaned in silver or flagged by a test.

| Row                 | File                        | Issue                                                       | Result                                                                    |
| ------------------- | --------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------- |
| `INV0000013` line 1 | `invoices_2026-12-12.jsonl` | Exact duplicate line                                        | Removed by dedup in `stg_invoices`                                        |
| `INV0000001` line 1 | `invoices_2026-12-13.jsonl` | Corrected amount (200.15) with newer `updated_at`           | `stg_invoices` keeps the latest version                                   |
| `INV9000001`        | `invoices_2026-12-12.jsonl` | NULL `vendor_id`                                            | **Warn:** `not_null` on `fct_invoices.vendor_id`                          |
| `INV9000002`        | `invoices_2026-12-12.jsonl` | Negative amount (−45.00)                                    | **Warn:** singular test `assert_no_negative_invoice_amounts`              |
| `INV9000003`        | `invoices_2026-12-12.jsonl` | Vendor `V999999` doesn't exist                              | **Warn:** `relationships` to `dim_vendor`                                 |
| `INV9000004`        | `invoices_2026-12-12.jsonl` | Company code `9000` doesn't exist                           | Not yet tested (next: `relationships` to `dim_company_code`)              |
| `INV9000005`        | `invoices_2026-12-12.jsonl` | EUR invoice on a USD company code                           | Not yet tested (next: currency consistency test)                          |
| `INV9000006`        | `invoices_2026-12-12.jsonl` | Due date before invoice date                                | Not yet tested (next: date-order test)                                    |
| `INV9000007`        | `invoices_2026-12-13.jsonl` | Late-arriving: dated Dec 11, arrives Dec 13                 | Loaded normally with its batch                                            |
| `V000001`           | `vendors_2026-12-12.jsonl`  | Country and payment terms changed                           | `dim_vendor` keeps both versions (SCD Type 2)                             |
| `PAY9000001`        | `payments_2026-12-13.jsonl` | 150.00 paid on a 100.00 invoice (`INV9000008`)              | `payment_status = 'overpaid'` in `fct_invoices`                           |
| `PAY9000002`        | `payments_2026-12-13.jsonl` | Invoice `INV9999999` doesn't exist                          | **Warn:** `relationships` from `stg_payments` to `stg_invoices`           |
| `PAY9000003`        | `payments_2026-12-13.jsonl` | Paid Dec 13, before its invoice date (Dec 14, `INV9000009`) | Not yet tested; produces a negative `days_to_pay` (next: date-order test) |
| `PAY9000004`        | `payments_2026-12-13.jsonl` | Negative payment (−20.00) on `INV9000007`                   | Not yet tested; invoice shows `partial` (next: range test)                |

`INV9000008` and `INV9000009` are clean supporting rows so that `PAY9000001` and `PAY9000003` reference real invoices.

## Data model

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

All metrics are computed by the MCP server from `GOLD.FCT_INVOICES`.

| Metric            | Definition                                                                |
| ----------------- | ------------------------------------------------------------------------- |
| `avg_days_to_pay` | Average days from invoice date to final payment, fully paid invoices only |
| `total_invoiced`  | Sum of invoice amounts, always split by currency                          |
| `open_balance`    | Sum of remaining balances owed, always split by currency                  |
| `invoice_count`   | Number of invoices                                                        |

- **Allowed groupings:** `vendor_name`, `vendor_country`, `company_code`, `payment_status`, `invoice_month`, `currency`
- **Allowed filter:** `company_code`
- **Currency rule:** money metrics are always grouped by currency, because adding USD and EUR together gives a meaningless number

## MCP server

The server (`mcp_server/server.py`) exposes two tools:

- `list_metrics`: the governed metrics, their definitions and the allowed groupings
- `run_metric(metric, group_by, company_code)`: computes one metric and returns the rows plus the definition used

**Safety rules**

- **Allowlists:** only metrics and groupings defined in the server can be requested; anything else is refused with a clear message
- **No AI-written SQL:** the AI picks a metric and a grouping; the server builds the query from its own fixed definitions
- **Bind parameters:** filter values are passed as parameters, never inserted into SQL text
- **Read-only access:** the server connects as `MINI_BEACON_MCP` with the `METRICS_READER` role, which can only read `GOLD`
- **Row limit:** results are capped at 500 rows
- **Audit log:** every call (metric, inputs, row count, failures) is written to `mcp_audit.log`

**Example questions**

- "What metrics are available?"
- "What's the average days to pay by vendor country?"
- "Total invoiced by company code" (answered split by currency)
- "Average days to pay by invoice description" (refused: not an allowed grouping)

## Data quality and testing

- 23 dbt tests across staging, intermediate and gold: keys (`unique`, `not_null`), allowed values, relationships between tables, and a singular test for negative amounts
- `unique` on `fct_invoices.invoice_id` guards against fan-out from the SCD Type 2 as-of join
- Tests that protect model structure fail the build (`error`); tests that flag the intentional dirty rows are set to `warn`, so known issues are reported without blocking the pipeline. A full `dbt build` currently finishes with 4 expected warnings

## Engineering practices

| Practice in this repo                                                      | Why it matters                                             |
| -------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Separate read/write roles; service users per component                     | Least-privilege access                                     |
| RSA key-pair authentication, no passwords                                  | Service accounts can't use passwords in Snowflake          |
| Secrets in `.env` and key files outside the repo; `.env.example` committed | No credentials in version control                          |
| Load log with transactions                                                 | Each file loads exactly once; a failure rolls back cleanly |
| Bronze is append-only                                                      | Raw history is kept, so corrections stay traceable         |
| MCP audit log                                                              | Every AI request is traceable                              |
| dbt tests on every layer                                                   | Numbers are checked before anyone uses them                |

## Build vs. buy

In a production setting, common sources would usually come through a managed connector such as Fivetran, or an integration platform such as Boomi. This project uses custom Python ingestion to model the case those tools don't cover: a source system with no native connector, where idempotent loading, load tracking and failure handling have to be built by hand.

## Design decisions

Key decisions and their trade-offs are recorded in [DECISIONS.md](DECISIONS.md), including:

- A load log with transactions instead of MERGE, because landing files are immutable
- Invoices keep only the latest version per line (corrections), while vendors keep every version (real changes)
- SCD Type 2 built with `LEAD()` instead of a dbt snapshot, because bronze already holds every vendor version
- Aggregating invoices and payments to invoice level before joining, to avoid fan-out
- Pinning `mcp<2`, since version 2 renamed `FastMCP` and changed its API

## Project status

- [x] Phase 0: Data design and generator
- [x] Phase 1: Python ingestion into bronze
- [x] Phase 2: dbt medallion models, tests and docs
- [ ] Phase 3: Dagster orchestration
- [x] Phase 4: MCP server with governed metrics
- [ ] Phase 5: CI and engineering practices

## What I'd do next

- **Dagster:** orchestrate the loader and dbt as one asset graph, mapping the bronze dbt sources to the loader's tables for full lineage, with a daily schedule and a sensor on the landing folder
- **More tests:** relationships to `dim_company_code`, currency consistency, date order (due date and payment date after invoice date) and non-negative payment amounts
- **Incremental models:** make the invoice fact incremental on `updated_at` for larger volumes
- **Metrics:** split overpaid amounts out of `open_balance`; add a true DPO calculation once cost data exists
- **CI:** GitHub Actions running `sqlfluff`, `pytest` and `dbt parse` on every pull request
- **Separate dbt user** from the loader, and a surrogate key on `dim_vendor`
- **Migrate to `mcp` 2.x** (`MCPServer`)
