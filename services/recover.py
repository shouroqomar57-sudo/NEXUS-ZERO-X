import os
import sys
import psycopg

tx_id = sys.argv[1]

with psycopg.connect(
    host="postgres",
    dbname="nexus_db",
    user="nexus_admin",
    password=os.environ["POSTGRES_PASSWORD"]
) as conn:

    with conn.cursor() as cur:

        # Verify evidence and recover transaction
        cur.execute("""
            UPDATE transactions AS t
            SET status = 'COMPLETED',
                updated_at = CURRENT_TIMESTAMP
            WHERE t.transaction_id = %s
            AND t.status = 'PROCESSING'

            AND EXISTS (
                SELECT 1 FROM ledger_entries l
                WHERE l.transaction_id = t.transaction_id
                AND l.entry_type = 'DEBIT'
                AND l.account_id = t.sender_id
                AND l.amount = t.amount
            )

            AND EXISTS (
                SELECT 1 FROM ledger_entries l
                WHERE l.transaction_id = t.transaction_id
                AND l.entry_type = 'CREDIT'
                AND l.account_id = t.receiver_id
                AND l.amount = t.amount
            )

            RETURNING transaction_id
        """, (tx_id,))

        if cur.fetchone() is None:
            raise SystemExit("RECOVERY REJECTED")

        # Record recovery
        cur.execute("""
            INSERT INTO recovery_records
            (transaction_id, proposed_action,
             reason, status, applied_at)
            VALUES (%s, 'MARK_COMPLETED',
            'Financial evidence verified',
            'APPLIED', CURRENT_TIMESTAMP)
        """, (tx_id,))

print("RECOVERY APPLIED SUCCESSFULLY")