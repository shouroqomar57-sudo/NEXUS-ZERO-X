WITH repaired AS (
    UPDATE transactions AS t
    SET status = 'COMPLETED',
        updated_at = CURRENT_TIMESTAMP
    WHERE t.transaction_id = 'TX-FAIL-001'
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
)
INSERT INTO recovery_records
(transaction_id, proposed_action, reason,
 sandbox_result, status, applied_at)
SELECT transaction_id,
       'MARK_COMPLETED',
       'Debit and credit records verified',
       '{"validation":"passed","mode":"manual"}'::jsonb,
       'APPLIED',
       CURRENT_TIMESTAMP
FROM repaired
RETURNING transaction_id, proposed_action, status;