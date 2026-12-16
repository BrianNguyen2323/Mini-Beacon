import snowflake.connector
import os
from dotenv import load_dotenv
load_dotenv()   

KEY_PATH = os.getenv('SNOWFLAKE_PRIVATE_KEY_PATH')
USER = os.getenv('SNOWFLAKE_USER')
ACCOUNT = os.getenv('SNOWFLAKE_ACCOUNT')
ROLE = os.getenv('SNOWFLAKE_ROLE')
WAREHOUSE = os.getenv('SNOWFLAKE_WAREHOUSE')
DATABASE = os.getenv('SNOWFLAKE_DATABASE')
SCHEMA = os.getenv('SNOWFLAKE_SCHEMA')

# try & finally to ensure the connection is closed.
con = snowflake.connector.connect(
user=USER,
private_key_file=KEY_PATH,
account=ACCOUNT,
role=ROLE,
warehouse=WAREHOUSE,
database=DATABASE,
schema=SCHEMA,)
try:
    cur = con.cursor().execute("SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE()")
    print(cur.fetchone())
finally:
    con.close()