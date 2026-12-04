#!/usr/bin/env bash
# Walk through the API once: register, login, open two accounts, deposit, transfer, view history.
set -euo pipefail
BASE=${1:-http://localhost:8000}
U="demo$RANDOM"
j() { python3 -c "import sys,json;print(json.load(sys.stdin)$1)"; }
post() { curl -s -X POST "$BASE$1" -H 'Content-Type: application/json' ${3:+-H "Authorization: Bearer $3"} ${4:+-H "Idempotency-Key: $4"} -d "${2:-{\}}"; }

echo "# register + login"
post /auth/register "{\"username\":\"$U\",\"password\":\"password123\"}"; echo
TOKEN=$(post /auth/login "{\"username\":\"$U\",\"password\":\"password123\"}" | j "['access_token']")
echo "token: ${TOKEN:0:32}..."
echo "# open two accounts"
A=$(post /accounts '{}' "$TOKEN"); B=$(post /accounts '{}' "$TOKEN"); echo "$A"; echo "$B"
AID=$(echo "$A" | j "['id']"); BNUM=$(echo "$B" | j "['number']")
echo "# deposit 50.00 into first account"
post /accounts/$AID/deposit '{"amount_cents":5000}' "$TOKEN"; echo
echo "# transfer 12.50 to second account"
post /transfers "{\"from_account_id\":$AID,\"to_account_number\":\"$BNUM\",\"amount_cents\":1250}" "$TOKEN" "key-$U" | python3 -c "import sys,json;t=json.load(sys.stdin);print({k:t[k] for k in ('id','kind','status','amount_cents')})"
echo "# transfer 999.00 (more than the balance) -> must fail"
post /transfers "{\"from_account_id\":$AID,\"to_account_number\":\"$BNUM\",\"amount_cents\":99900}" "$TOKEN"; echo
echo "# history of first account"
curl -s $BASE/accounts/$AID/transactions -H "Authorization: Bearer $TOKEN" | python3 -c "
import sys,json
for t in json.load(sys.stdin): print(t['kind'],t['status'],t['amount_cents'],t['reason'])"
