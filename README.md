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

## Source data

<!-- Table list, columns, grain of each table, master vs. transactional -->

### Intentional data quality issues

<!-- List each dirty row injected by the generator and which layer/test handles it -->

## Data model

<!-- Bronze / silver / gold models, grain of each fact table, dbt lineage screenshot -->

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
- [ ] Phase 1: Python ingestion into bronze
- [ ] Phase 2: dbt medallion models, tests and docs
- [ ] Phase 3: Dagster orchestration
- [ ] Phase 4: MCP server with governed metrics
- [ ] Phase 5: CI and engineering practices

## What I'd do next

<!-- Future improvements and stretch goals -->
