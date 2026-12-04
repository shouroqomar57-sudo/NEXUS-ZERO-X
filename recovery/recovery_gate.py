import subprocess
import sys
import json
from decimal import Decimal

tx_id = sys.argv[1]


def query(container, user, database, sql):
    result = subprocess.run(
        ["docker", "exec", "-i", container,
         "psql", "-X", "-U", user, "-d", database,
         "-Atq", "-v", "ON_ERROR_STOP=1",
         "-v", f"tx_id={tx_id}"],
        input=sql,
        capture_output=True,
        text=True,
        check=True
    )
    return result.stdout.strip()


# Read the actual sandbox validation record
approved = query(
    "nexus-sandbox", "sandbox_admin", "sandbox_db",
    """
    SELECT sandbox_result - 'validation'
    FROM recovery_records
    WHERE transaction_id = :'tx_id'
    AND proposed_action = 'MARK_COMPLETED'
    AND status = 'VALIDATED'
    AND sandbox_result->>'validation' = 'passed'
    ORDER BY recovery_id DESC
    LIMIT 1;
    """
)

# Read the original transaction details
original = query(
    "nexus-postgres", "nexus_admin", "nexus_db",
    """
    SELECT jsonb_build_object(
        'sender_id', sender_id,
        'receiver_id', receiver_id,
        'amount', amount
    )
    FROM transactions
    WHERE transaction_id = :'tx_id'
    AND status = 'PROCESSING';
    """
)

# Compare validation with the original transaction
if not approved or not original:
    raise SystemExit("ACCESS DENIED")

if json.loads(approved, parse_float=Decimal) != \
   json.loads(original, parse_float=Decimal):
    raise SystemExit("ACCESS DENIED: Data mismatch")

print("SECURITY GATE PASSED", flush=True)

subprocess.run(
    ["docker", "compose", "run", "--rm", "--build",
     "app", "python", "recover.py", tx_id],
    check=True
)