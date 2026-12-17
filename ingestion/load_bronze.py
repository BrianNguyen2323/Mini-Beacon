import json
import logging

from snowflake.connector.errors import ProgrammingError

from config import LANDING_DIR, TABLES
from db import ensure_table, get_connection, insert_rows

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def build_row(record, table, source_file, batch_id):
    """One tuple per JSON record: source columns in TABLES order, then metadata."""
    values = tuple(record.get(col) for col in TABLES[table])
    return values + (source_file, batch_id)


def read_rows(path, table):
    """Read one JSON Lines file into a list of row tuples."""
    source_file = path.name                       # "invoices_2026-12-10.json"
    batch_id = path.stem.rsplit("_", 1)[-1]       # "2026-12-10" or "initial"
    rows = []
    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            record = json.loads(line)
            rows.append(build_row(record, table, source_file, batch_id))
    return rows


def main():
    con = get_connection()
    try:
        for table in TABLES:
            ensure_table(con, table)
            logger.info("Ensured table %s exists", table)

        for path in sorted(LANDING_DIR.glob("*/*.json")):
            table = path.parent.name
            if table not in TABLES:
                logger.warning("Skipping %s: unknown folder '%s'", path.name, table)
                continue

            try:
                rows = read_rows(path, table)
                if rows:
                    insert_rows(con, table, rows)
                logger.info("Loaded %d rows from %s into %s", len(rows), path.name, table)
            except json.JSONDecodeError:
                logger.exception("Malformed JSON in %s, file skipped", path.name)
            except ProgrammingError:
                logger.exception("Snowflake rejected %s, file skipped", path.name)
    finally:
        con.close()


if __name__ == "__main__":
    main()