# Simulated Banking Platform (CI/CD + Kubernetes + Monitoring lab)

A small FastAPI banking service built to demonstrate DevOps practice end to end.

```
 push ──▶ GitHub Actions: ruff + pytest ─▶ build image ─▶ push GHCR ─▶ deploy to kind + smoke test
                                                                              │
 client ─▶ Service ─▶ bank-api x2-5 (HPA) ─▶ Postgres        Prometheus ◀─scrape /metrics─┘
                                                                  │  alerts.yml        Grafana dashboard
```

## API
| Endpoint | Purpose |
|---|---|
| `POST /auth/register`, `/auth/login` | Registration, JWT login |
| `POST /accounts`, `GET /accounts`, `GET /accounts/{id}` | Account management (owner-only) |
| `POST /accounts/{id}/deposit` | Simulated funding |
| `POST /transfers` (+ `Idempotency-Key` header) | Atomic fund transfer; failures are recorded |
| `GET /accounts/{id}/transactions` | Transaction history |
| `/healthz` `/readyz` `/metrics` | Liveness, readiness (checks DB), Prometheus |

Money is stored as integer cents. Replaying a transfer with the same idempotency key never double-spends.

## Run it
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
make test lint            # 12 tests
make cluster deploy       # kind cluster + app + Postgres + Prometheus + Grafana
make monitor-ui           # API :8000, Grafana :3000 (dashboard "Banking Platform"), Prometheus :9090
make load                 # in another terminal: traffic incl. ~10% failing transfers
make chaos-on             # 30% HTTP 500s + 800ms latency -> watch alerts fire
make chaos-off
make clean                # delete cluster
```
Without Kubernetes: `docker compose up --build` (same stack, ports 8000/3000/9090).

## Monitoring requirements -> implementation
| Requirement | Metric | Alert (`monitoring/alerts.yml`) |
|---|---|---|
| Transaction failures | `bank_transfers_total{status,reason}` | HighTransferFailureRate (>20% for 2m) |
| Application availability | `up{job="bank-api"}`, 5xx ratio, probes | ApiDown, HighServerErrorRate |
| Response times | `http_request_duration_seconds` histogram | SlowResponses (p95 > 500ms) |

## Kubernetes features shown
Rolling updates with zero unavailable, readiness/liveness probes, resource requests/limits, HPA, PodDisruptionBudget, Secrets, namespaces, Prometheus service discovery with RBAC.

## Known lab simplifications
Postgres uses `emptyDir` (data lost on restart), secrets are plaintext in `k8s/10-postgres.yaml`, no Alertmanager routing, no TLS/ingress. Each is a good "next step" exercise.
For CI/CD, push this folder to a GitHub repo; the workflow uses `GITHUB_TOKEN` to publish to GHCR.
