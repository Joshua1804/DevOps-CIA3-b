"""Traffic generator: creates users, moves money, and deliberately triggers failures
(insufficient funds) so dashboards and alerts have something to show.

Usage: python scripts/loadgen.py http://localhost:8000 [seconds] [fail_ratio]
"""
import json
import random
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
DURATION = int(sys.argv[2]) if len(sys.argv) > 2 else 60
FAIL_RATIO = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1


def call(method, path, body=None, token=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except OSError:
        return 0, {}


def retry(method, path, body=None, token=None, tries=30):
    """Setup calls retry so the generator also works while chaos mode injects 5xx errors."""
    for _ in range(tries):
        status, data = call(method, path, body, token)
        if status < 500 and status != 0:
            return status, data
    raise SystemExit(f"{method} {path} kept failing")


def setup(name):
    retry("POST", "/auth/register", {"username": name, "password": "password123"})
    _, t = retry("POST", "/auth/login", {"username": name, "password": "password123"})
    tok = t["access_token"]
    _, acct = retry("POST", "/accounts", token=tok)
    retry("POST", f"/accounts/{acct['id']}/deposit", {"amount_cents": 100_000}, tok)
    return tok, acct


suffix = random.randint(0, 99999)
a_tok, a = setup(f"load-a-{suffix}")
_, b = setup(f"load-b-{suffix}")
end, ok, bad = time.time() + DURATION, 0, 0
while time.time() < end:
    amt = 10_000_000 if random.random() < FAIL_RATIO else random.randint(1, 100)
    s, _ = call("POST", "/transfers", {"from_account_id": a["id"], "to_account_number": b["number"],
                                        "amount_cents": amt}, a_tok)
    ok, bad = (ok + 1, bad) if s == 201 else (ok, bad + 1)
    call("GET", f"/accounts/{a['id']}/transactions", token=a_tok)
    time.sleep(0.05)
print(f"done: {ok} succeeded, {bad} failed")
