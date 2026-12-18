import os

import snowflake.connector
from dotenv import load_dotenv

from config import METADATA, TABLES

load_dotenv()


def get_connection():
    """Open one Snowflake connection using key-pair auth from .env."""
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        private_key_file=os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA"),
    )


def ensure_table(con, table):
    """Create the bronze table if it doesn't exist. Every source column is VARCHAR (raw)."""
    column_defs = ", ".join(f"{col} VARCHAR" for col in TABLES[table] + METADATA)
    sql = (
        f"CREATE TABLE IF NOT EXISTS {table.upper()} ("
        f"{column_defs}, "
        f"_loaded_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP())"
    )
    with con.cursor() as cur:
        cur.execute(sql)


def insert_rows(con, table, rows):
    """Insert many rows at once using bind parameters."""
    columns = TABLES[table] + METADATA
    column_list = ", ".join(columns)
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO {table.upper()} ({column_list}) VALUES ({placeholders})"
    with con.cursor() as cur:
        cur.executemany(sql, rows)
        
def ensure_load_log(con):
    """Create the tracking table if it doesn't exist."""
    with con.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS _LOAD_LOG (
                file_name       VARCHAR,
                table_name      VARCHAR,
                batch_id        VARCHAR,
                row_count       VARCHAR,
                status          VARCHAR,
                error_message   VARCHAR,
                loaded_at       TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
            )
        """)
        
def get_loaded_files(con):
    """Return the set of file names already loaded successfully."""
    with con.cursor() as cur:
        cur.execute("SELECT DISTINCT file_name FROM _LOAD_LOG WHERE status = 'loaded'")
        return {row[0] for row in cur.fetchall()}

def log_load(con, file_name, table, batch_id, row_count, status, error_message=None):
    """Write one row to the load log."""
    with con.cursor() as cur:
        cur.execute(
            "INSERT INTO _LOAD_LOG (file_name, table_name, batch_id, row_count, status, error_message) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (file_name, table, batch_id, row_count, status, error_message),
        )