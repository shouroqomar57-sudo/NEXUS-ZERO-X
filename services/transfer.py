
import os
import psycopg
from decimal import Decimal


class DuplicateTransactionError(Exception):
    pass


def transfer(sender, receiver, amount, tx_id):

    # Validate transaction data
    if sender == receiver:
        raise ValueError("Sender and receiver must be different")

    if not amount.is_finite() or amount <= Decimal("0"):
        raise ValueError("Invalid amount")

    if amount >= Decimal("10000000000"):
        raise ValueError("Amount exceeds allowed limit")

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Only two decimal places are allowed")

    # Connect to PostgreSQL
    with psycopg.connect(
        host="postgres",
        dbname="nexus_db",
        user="nexus_admin",
        password=os.environ["POSTGRES_PASSWORD"]
    ) as conn:

        with conn.cursor() as cur:

            # Check and lock both accounts
            cur.execute("""
                SELECT account_id
                FROM accounts
                WHERE account_id IN (%s, %s)
                ORDER BY account_id
                FOR UPDATE
            """, (sender, receiver))

            if len(cur.fetchall()) != 2:
                raise ValueError("Account does not exist")

            # Register transaction only once
            cur.execute("""
                INSERT INTO transactions
                (transaction_id, sender_id, receiver_id, amount, status)
                VALUES (%s, %s, %s, %s, 'PROCESSING')
                ON CONFLICT (transaction_id) DO NOTHING
            """, (tx_id, sender, receiver, amount))

            if cur.rowcount != 1:
                raise DuplicateTransactionError(
                    "Transaction already exists"
                )

            # Debit sender
            cur.execute("""
                UPDATE accounts
                SET balance = balance - %s
                WHERE account_id = %s AND balance >= %s
            """, (amount, sender, amount))

            if cur.rowcount != 1:
                raise ValueError("Insufficient balance")

            # Credit receiver
            cur.execute("""
                UPDATE accounts
                SET balance = balance + %s
                WHERE account_id = %s
            """, (amount, receiver))

            # Record financial movements
            cur.execute("""
                INSERT INTO ledger_entries
                (transaction_id, account_id, entry_type, amount)
                VALUES (%s, %s, 'DEBIT', %s),
                       (%s, %s, 'CREDIT', %s)
            """, (
                tx_id, sender, amount,
                tx_id, receiver, amount
            ))

            # Mark transaction as completed
            cur.execute("""
                UPDATE transactions
                SET status = 'COMPLETED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE transaction_id = %s
            """, (tx_id,))

    return {
        "transaction_id": tx_id,
        "status": "COMPLETED"
    }
