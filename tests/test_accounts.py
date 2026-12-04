from conftest import make_user


def test_deposit_and_history(client):
    h, acct = make_user(client, "alice", funded=5000)
    assert acct["balance_cents"] == 5000
    hist = client.get(f"/accounts/{acct['id']}/transactions", headers=h).json()
    assert [t["kind"] for t in hist] == ["deposit"]


def test_cannot_access_other_users_account(client):
    _, a = make_user(client, "alice")
    hb, _ = make_user(client, "bob")
    assert client.get(f"/accounts/{a['id']}", headers=hb).status_code == 404
    assert client.post(f"/accounts/{a['id']}/deposit", headers=hb, json={"amount_cents": 1}).status_code == 404


def test_deposit_must_be_positive(client):
    h, a = make_user(client, "alice")
    assert client.post(f"/accounts/{a['id']}/deposit", headers=h, json={"amount_cents": 0}).status_code == 422
