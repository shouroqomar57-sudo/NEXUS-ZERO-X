UPDATE transactions AS t
SET status = 'COMPLETED',
    updated_at = CURRENT_TIMESTAMP
WHERE t.transaction_id = 'TX-FAIL-001'
AND t.status = 'PROCESSING'

AND EXISTS (
    SELECT 1 FROM ledger_entries AS l
    WHERE l.transaction_id = t.transaction_id
    AND l.entry_type = 'DEBIT'
    AND l.account_id = t.sender_id
    AND l.amount = t.amount
)

AND EXISTS (
    SELECT 1 FROM ledger_entries AS l
    WHERE l.transaction_id = t.transaction_id
    AND l.entry_type = 'CREDIT'
    AND l.account_id = t.receiver_id
    AND l.amount = t.amount
)

RETURNING transaction_id, status;