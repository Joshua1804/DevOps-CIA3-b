def test_register_login_and_protected_route(client):
    assert client.post("/auth/register", json={"username": "alice", "password": "password123"}).status_code == 201
    assert client.post("/auth/register", json={"username": "alice", "password": "password123"}).status_code == 409
    assert client.post("/auth/login", json={"username": "alice", "password": "wrongpass1"}).status_code == 401
    tok = client.post("/auth/login", json={"username": "alice", "password": "password123"}).json()["access_token"]
    assert client.get("/accounts", headers={"Authorization": f"Bearer {tok}"}).status_code == 200


def test_no_token_or_bad_token_rejected(client):
    assert client.get("/accounts").status_code == 401
    assert client.get("/accounts", headers={"Authorization": "Bearer garbage"}).status_code == 401
