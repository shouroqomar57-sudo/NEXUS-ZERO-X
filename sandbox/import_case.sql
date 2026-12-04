-- Read the exported case
CREATE TEMP TABLE case_data AS
SELECT pg_read_file('/tmp/case.json')::jsonb AS payload;

-- Import accounts
INSERT INTO accounts (account_id, balance, created_at)
SELECT a.account_id, a.balance, a.created_at
FROM case_data
CROSS JOIN LATERAL
jsonb_populate_recordset(NULL::accounts, payload->'accounts') AS a;

-- Import transaction
INSERT INTO transactions
(transaction_id, sender_id, receiver_id, amount,
 status, created_at, updated_at)
SELECT t.transaction_id, t.sender_id, t.receiver_id,
       t.amount, t.status, t.created_at, t.updated_at
FROM case_data
CROSS JOIN LATERAL
jsonb_populate_record(NULL::transactions, payload->'transaction') AS t;

-- Import ledger entries
INSERT INTO ledger_entries
(transaction_id, account_id, entry_type, amount, created_at)
SELECT l.transaction_id, l.account_id,
       l.entry_type, l.amount, l.created_at
FROM case_data
CROSS JOIN LATERAL
jsonb_populate_recordset(NULL::ledger_entries, payload->'ledger') AS l;