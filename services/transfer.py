import os
import psycopg
from decimal import Decimal

sender = "TEST001"
receiver = "TEST002"
amount = Decimal("100.00")
tx_id = "TX-DEMO-001"

with psycopg.connect(
    host="postgres",
    dbname="nexus_db",
    user="nexus_admin",
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    with conn.cursor() as cur:

        # Create a test receiver account
        cur.execute("""
            INSERT INTO accounts (account_id, balance)
            VALUES (%s, 500)
            ON CONFLICT (account_id) DO NOTHING
        """, (receiver,))

        # Register the transaction only once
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

        # Mark transaction as completed
        cur.execute("""
            UPDATE transactions
            SET status = 'COMPLETED',
                updated_at = CURRENT_TIMESTAMP
            WHERE transaction_id = %s
        """, (tx_id,))

print("Transfer completed successfully!")