import json
import logging

from snowflake.connector.errors import ProgrammingError

from config import LANDING_DIR, TABLES
from db import ensure_table, get_connection, insert_rows, ensure_load_log, get_loaded_files, log_load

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
        ensure_load_log(con)
        for table in TABLES:
            ensure_table(con, table)
            logger.info("Ensured table %s exists", table)
            
        already_loaded = get_loaded_files(con)

        for path in sorted(LANDING_DIR.glob("*/*.jsonl")):
            table = path.parent.name
            batch_id = path.stem.rsplit("_", 1)[-1]
            if table not in TABLES:
                logger.warning("Skipping %s: unknown folder '%s'", path.name, table)
                continue
            if path.name in already_loaded:
                logger.info("Skipping %s: already loaded", path.name)
                continue

            try:
                rows = read_rows(path, table)

                con.cursor().execute("BEGIN")               # start a transaction
                if rows:
                    insert_rows(con, table, rows)
                log_load(con, path.name, table, batch_id, len(rows), "loaded")
                con.commit()                                # both saved together

                logger.info("Loaded %d rows from %s into %s", len(rows), path.name, table)

            except (json.JSONDecodeError, ProgrammingError) as error:
                con.rollback()                              # undo any partial insert
                log_load(con, path.name, table, batch_id, 0, "failed", str(error))
                logger.exception("Failed to load %s", path.name)
    finally:
        con.close()


if __name__ == "__main__":
    main()