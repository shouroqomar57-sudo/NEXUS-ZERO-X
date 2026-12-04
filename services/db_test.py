import os
import psycopg

with psycopg.connect(
    host="postgres",
    port=5432,
    dbname="nexus_db",
    user="nexus_admin",
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    print("Database connected successfully!")

    with conn.cursor() as cur:
        cur.execute("SELECT account_id, balance FROM accounts")
        print(cur.fetchall())