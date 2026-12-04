import os
import sys
import psycopg
from pathlib import Path

tx_id = sys.argv[1]

with psycopg.connect(
    host="postgres",
    dbname="nexus_db",
    user="nexus_admin",
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    with conn.cursor() as cur:
        cur.execute("""
            SELECT jsonb_build_object(
                'transaction', to_jsonb(t),
                'accounts', (
                    SELECT jsonb_agg(a)
                    FROM accounts a
                    WHERE a.account_id IN
                    (t.sender_id, t.receiver_id)
                ),
                'ledger', (
                    SELECT jsonb_agg(l)
                    FROM ledger_entries l
                    WHERE l.transaction_id = t.transaction_id
                )
            )::text
            FROM transactions t
            WHERE t.transaction_id = %s
        """, (tx_id,))

        result = cur.fetchone()

        if result is None:
            raise SystemExit("Transaction not found")

        Path("/output/case_auto.json").write_text(
            result[0], encoding="utf-8"
        )

print("Snapshot created successfully!")