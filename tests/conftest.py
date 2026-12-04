import os

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestClient(app)


def make_user(client, name, funded=0):
    """Register + login, open an account, optionally deposit. Returns (headers, account)."""
    client.post("/auth/register", json={"username": name, "password": "password123"})
    token = client.post("/auth/login", json={"username": name, "password": "password123"}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    acct = client.post("/accounts", headers=h).json()
    if funded:
        acct = client.post(f"/accounts/{acct['id']}/deposit", headers=h, json={"amount_cents": funded}).json()
    return h, acct
