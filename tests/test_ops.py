from conftest import make_user


def test_health_ready(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_metrics_expose_transfer_failures_and_latency(client):
    ha, a = make_user(client, "alice", funded=10)
    _, b = make_user(client, "bob")
    client.post("/transfers", headers=ha, json={
        "from_account_id": a["id"], "to_account_number": b["number"], "amount_cents": 999})
    body = client.get("/metrics").text
    assert 'bank_transfers_total{reason="insufficient_funds",status="failed"}' in body
    assert "http_request_duration_seconds_bucket" in body
    assert 'path="/transfers"' in body
