from conftest import make_user


def _xfer(client, h, src, dst, amt, key=None):
    headers = dict(h)
    if key:
        headers["Idempotency-Key"] = key
    return client.post("/transfers", headers=headers, json={
        "from_account_id": src["id"], "to_account_number": dst["number"], "amount_cents": amt})


def test_successful_transfer_moves_money(client):
    ha, a = make_user(client, "alice", funded=10_000)
    hb, b = make_user(client, "bob")
    assert _xfer(client, ha, a, b, 2_500).status_code == 201
    assert client.get(f"/accounts/{a['id']}", headers=ha).json()["balance_cents"] == 7_500
    assert client.get(f"/accounts/{b['id']}", headers=hb).json()["balance_cents"] == 2_500
    assert len(client.get(f"/accounts/{b['id']}/transactions", headers=hb).json()) == 1


def test_insufficient_funds_fails_and_is_recorded(client):
    ha, a = make_user(client, "alice", funded=100)
    _, b = make_user(client, "bob")
    r = _xfer(client, ha, a, b, 500)
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "insufficient_funds"
    assert client.get(f"/accounts/{a['id']}", headers=ha).json()["balance_cents"] == 100
    hist = client.get(f"/accounts/{a['id']}/transactions", headers=ha).json()
    assert hist[0]["status"] == "failed"


def test_unknown_destination_and_self_transfer(client):
    ha, a = make_user(client, "alice", funded=100)
    assert client.post("/transfers", headers=ha, json={
        "from_account_id": a["id"], "to_account_number": "000", "amount_cents": 1}).status_code == 404
    assert _xfer(client, ha, a, a, 1).status_code == 422


def test_cannot_transfer_from_someone_elses_account(client):
    _, a = make_user(client, "alice", funded=100)
    hb, b = make_user(client, "bob")
    assert _xfer(client, hb, a, b, 1).status_code == 404


def test_idempotency_key_prevents_double_spend(client):
    ha, a = make_user(client, "alice", funded=1_000)
    _, b = make_user(client, "bob")
    r1 = _xfer(client, ha, a, b, 400, key="abc")
    r2 = _xfer(client, ha, a, b, 400, key="abc")
    assert r1.json()["id"] == r2.json()["id"]
    assert client.get(f"/accounts/{a['id']}", headers=ha).json()["balance_cents"] == 600
