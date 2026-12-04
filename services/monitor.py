import os
import psycopg

with psycopg.connect(
    host="postgres",
    dbname="nexus_db",
    user="nexus_admin",
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    with conn.cursor() as cur:

        cur.execute("""
            SELECT t.transaction_id, t.status,
                   l.entry_type, l.account_id, l.amount
            FROM transactions t
            LEFT JOIN ledger_entries l
            ON t.transaction_id = l.transaction_id
            WHERE t.status = 'PROCESSING'
            ORDER BY t.transaction_id, l.entry_type DESC
        """)

        for row in cur.fetchall():
            print("SUSPICIOUS:", row)