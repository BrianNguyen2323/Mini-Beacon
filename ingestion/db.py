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