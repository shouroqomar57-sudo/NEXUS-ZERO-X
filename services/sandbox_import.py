import os
import json
import psycopg
from decimal import Decimal

# Read the snapshot
with open("/input/case.json", encoding="utf-8") as file:
    case = json.load(file, parse_float=Decimal)

t = case["transaction"]

# Connect to the sandbox only
with psycopg.connect(
    host="sandbox-db",
    dbname="sandbox_db",
    user="sandbox_admin",
    password=os.environ["SANDBOX_PASSWORD"]
) as conn:

    with conn.cursor() as cur:

        # Import accounts
        for a in case["accounts"]:
            cur.execute("""
                INSERT INTO accounts (account_id, balance)
                VALUES (%s, %s)
                ON CONFLICT (account_id) DO NOTHING
            """, (a["account_id"], a["balance"]))

            cur.execute("""
                SELECT balance FROM accounts
                WHERE account_id = %s
            """, (a["account_id"],))

            if cur.fetchone()[0] != Decimal(str(a["balance"])):
                raise ValueError("Sandbox balance mismatch")

        # Import transaction
        cur.execute("""
            INSERT INTO transactions
            (transaction_id, sender_id, receiver_id,
             amount, status, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            t["transaction_id"], t["sender_id"],
            t["receiver_id"], t["amount"], t["status"],
            t["created_at"], t["updated_at"]
        ))

        # Import ledger entries
        for l in case["ledger"] or []:
            cur.execute("""
                INSERT INTO ledger_entries
                (transaction_id, account_id,
                 entry_type, amount, created_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                l["transaction_id"], l["account_id"],
                l["entry_type"], l["amount"], l["created_at"]
            ))

print("Sandbox import completed successfully!")