## Decision to use uv over traditional pip and venv

---

> uv is a single tool that covers all the traditional setup of creating and managing the virtual environment, installs packages faster than pip, and has built in lockfile.

> downside is small eventhough it is a newer tool and may not be fully adopted by some legacy packages

> If something does break, I can export a requirements.txt and fall back to the traditional pip + venv methods since uv uses the standard pyproject.toml

---

## Decisions on realism in the fake generated data

---

> I could make the data extraction more realistic such as details such as a payment can't happen after the data's extract date. So anything after the extract date should be considered unpaid.

> Keeping things simple some things like the company codes were hard-coded in instead of generating as it would be a small table

> Another detail to keep simplicity was keeping the dates confined to just this year. It may take away from the realism and practice with dbt and SQL later but again it is simple to quickly build this project. Same reasoning falls for vendors being able to change country or terms between batches, and also the multiple lines for invoices.

> I will include late payments or other purposeful injections of dirty rows including duplicate invoice line, NULL vendor_id, and negative amounts, as part of practing dbt.

> For the invoices, I decided to add details for each invoice having multiple lines per invoice to include descriptions of the invoice. I chose to include these to closer simulate what SAP might have. These invoices will be stored on json lines with line numbers per invoice rather than a nested invoice since it would require more work in dbt and with Snowflake needing to flatten the invoice line.

> Payments and Invoices .json files are organized in batches to mirror an API extract by daily batch extractions, rather than just one big .json file

> Currently Payments are per line, not per invoice. So with the generated data one invoice has multiple lines but due to the Faker generated data some amounts on the invoice were paid, in full or partial, and some lines are unpaid. So, it is a bit unrealistic as a company would pay the whole invoice not just one line, or item, at a time. _For now I plan to keep it this way and practice dbt and SQL by handling this known limitation there; however, the data might not be as clean_

---

## Decisions on Snowflake infastructure

> I considered 3 main key factors for the data warehouse: least-privilege, security, and cost guardrails. When running the initial script in Snowflake I created a role acting as a resource monitor that will notify me, with a 20-credit quota, triggering on 80 percent usage and will suspend at 100%. The main roles, all separated roles, all have least privilege to prevent compromising any data outside of their specified roles. A metric reader can only select from the GOLD table with read only to prevent any writing or deletion. A loader role called transformer is only allowed to build tables in the project database, and both these roles do not run on accountadmin to prevent any unwanted changes.

---

## Decisions for dbt staging

> I had two options between dbt snapshot on stg_vendors or rebuild history from bronze with window functions
> I chose window functions (LEAD over vendor_id ordered by updated_at) because bronze is append-only and already contains every vendor version. A snapshot only records changes between its own runs, so it would miss history that was loaded before it started, and it requires one row per key.
> Trade-off: depends on bronze keeping every version and on updated_at being reliable. If the source ever overwrote records in place, a scheduled snapshot would be needed to capture changes going forward.

> Another decision was allowing vendors to keep every version, but for invoices they onky keep the latest version per line. I decided to consider a newer version as the correction to replace an old value. Staging the invoices keeps only the latest version per invoice_id + the line_no, so totals aren't double counted. This helps with a clean table in the Silver stage and we can always trace the history looking at Bronze since it was append only. However, the main trade off is assuming that the updated_at is reliable for ordering versions.
