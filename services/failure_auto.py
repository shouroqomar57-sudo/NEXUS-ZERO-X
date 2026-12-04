import os
import psycopg
from decimal import Decimal

sender = "AUTO001"
receiver = "AUTO002"
amount = Decimal("50.00")
tx_id = "TX-AUTO-001"

with psycopg.connect(
    host="postgres",
    dbname="nexus_db",
    user="nexus_admin",
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    with conn.cursor() as cur:

        # Register transaction
        cur.execute("""
            INSERT INTO transactions
            (transaction_id, sender_id, receiver_id, amount, status)
            VALUES (%s, %s, %s, %s, 'PROCESSING')
            ON CONFLICT (transaction_id) DO NOTHING
        """, (tx_id, sender, receiver, amount))

        if cur.rowcount != 1:
            raise SystemExit("Transaction already exists")

        # Debit sender
        cur.execute("""
            UPDATE accounts SET balance = balance - %s
            WHERE account_id = %s AND balance >= %s
        """, (amount, sender, amount))

        if cur.rowcount != 1:
            raise ValueError("Insufficient balance")

        # Credit receiver
        cur.execute("""
            UPDATE accounts SET balance = balance + %s
            WHERE account_id = %s
        """, (amount, receiver))

        # Record financial movements
        cur.execute("""
            INSERT INTO ledger_entries
            (transaction_id, account_id, entry_type, amount)
            VALUES (%s, %s, 'DEBIT', %s),
                   (%s, %s, 'CREDIT', %s)
        """, (tx_id, sender, amount,
              tx_id, receiver, amount))

print("SIMULATED FAILURE: Transaction status was not updated!")
