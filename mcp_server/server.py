import logging
import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import snowflake.connector
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

# MCP over stdio uses stdout for the protocol: never print(). Log to a file instead.
logging.basicConfig(filename=REPO_ROOT / "mcp_audit.log", level=logging.INFO,
                    format="%(asctime)s %(message)s")
logger = logging.getLogger("mini_beacon_mcp")

mcp = FastMCP("mini-beacon")

# The governed layer: the ONLY metrics and groupings the AI can ask for
METRICS = {
    "avg_days_to_pay": {
        "description": "Average days from invoice date to final payment, fully paid invoices only.",
        "sql": "round(avg(days_to_pay), 1)",
        "money": False,
    },
    "total_invoiced": {
        "description": "Sum of invoice amounts. Always split by currency.",
        "sql": "sum(invoice_amount)",
        "money": True,
    },
    "open_balance": {
        "description": "Remaining balance still owed. Always split by currency.",
        "sql": "sum(open_balance)",
        "money": True,
    },
    "invoice_count": {
        "description": "Total number of invoices.",
        "sql": "count(*)",
        "money": False,
    },
}
GROUP_BYS = {"vendor_name", "vendor_country", "company_code", "payment_status", "invoice_month", "currency"}


def get_connection():
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("MCP_SNOWFLAKE_USER"),
        private_key_file=os.getenv("MCP_SNOWFLAKE_PRIVATE_KEY_PATH"),
        role=os.getenv("MCP_SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema="GOLD",
    )


def _clean(value):
    """Make Snowflake values JSON-friendly for the AI."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


@mcp.tool()
def list_metrics() -> dict:
    """List the governed accounts payable metrics and the groupings each allows."""
    return {
        "metrics": {name: m["description"] for name, m in METRICS.items()},
        "allowed_group_by": sorted(GROUP_BYS),
        "allowed_filters": ["company_code"],
    }


@mcp.tool()
def run_metric(metric: str, group_by: str | None = None, company_code: str | None = None) -> dict:
    """Compute one governed metric from the gold invoice fact table."""
    if metric not in METRICS:
        return {"error": f"Unknown metric '{metric}'. Call list_metrics to see the options."}
    if group_by is not None and group_by not in GROUP_BYS:
        return {"error": f"Grouping by '{group_by}' is not allowed. Allowed: {sorted(GROUP_BYS)}"}

    definition = METRICS[metric]

    columns = [group_by] if group_by else []
    if definition["money"] and "currency" not in columns:
        columns.append("currency")             # never add up different currencies

    sql = f"select {', '.join(columns + [definition['sql'] + ' as value'])} from FCT_INVOICES"
    params = []
    if company_code:
        sql += " where company_code = %s"       # value goes in as a bind parameter
        params.append(company_code)
    if columns:
        sql += f" group by {', '.join(columns)}"
    sql += " order by value desc nulls last limit 500"

    try:
        con = get_connection()
        try:
            with con.cursor(snowflake.connector.DictCursor) as cur:
                cur.execute(sql, params or None)
                rows = [{k.lower(): _clean(v) for k, v in row.items()} for row in cur.fetchall()]
        finally:
            con.close()
    except Exception:
        logger.exception("metric=%s group_by=%s company_code=%s FAILED", metric, group_by, company_code)
        return {"error": "The query failed. Check mcp_audit.log for details."}

    logger.info("metric=%s group_by=%s company_code=%s rows=%d", metric, group_by, company_code, len(rows))
    return {"metric": metric, "definition": definition["description"], "rows": rows}


if __name__ == "__main__":
    mcp.run()