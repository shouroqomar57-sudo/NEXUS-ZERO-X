import os
import sys
import psycopg

tx_id = sys.argv[1]

with psycopg.connect(
    host="sandbox-db",
    dbname="sandbox_db",
    user="sandbox_admin",
    password=os.environ["SANDBOX_PASSWORD"]
) as conn:

    with conn.cursor() as cur:
        cur.execute("""
            WITH verified AS (
                UPDATE transactions AS t
                SET status = 'COMPLETED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE t.transaction_id = %s
                AND t.status IN ('PROCESSING', 'COMPLETED')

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

                RETURNING transaction_id,
                          sender_id, receiver_id, amount
            )

            INSERT INTO recovery_records
            (transaction_id, proposed_action,
             reason, sandbox_result, status)

            SELECT transaction_id,
                   'MARK_COMPLETED',
                   'Financial evidence verified',
                   jsonb_build_object(
                       'validation', 'passed',
                       'sender_id', sender_id,
                       'receiver_id', receiver_id,
                       'amount', amount
                   ),
                   'VALIDATED'
            FROM verified
            RETURNING recovery_id
        """, (tx_id,))

        result = cur.fetchone()

        if result is None:
            raise SystemExit("VALIDATION FAILED")

print("VALIDATION PASSED")
print("Validation record saved:", result[0])