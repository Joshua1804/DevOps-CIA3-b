.PHONY: test lint run build cluster deploy monitor-ui load chaos-on chaos-off clean
test:    ; .venv/bin/pytest -q
lint:    ; .venv/bin/ruff check .
run:     ; .venv/bin/uvicorn app.main:app --reload
build:   ; docker build -t bank-api:local .
cluster: ; kind create cluster --name bank
deploy: build
	kind load docker-image bank-api:local --name bank
	./scripts/gen-monitoring.sh
	kubectl apply -f k8s/00-namespace.yaml
	kubectl apply -f k8s/10-postgres.yaml
	kubectl apply -f k8s/20-app.yaml
	kubectl apply -f k8s/30-monitoring.yaml
	kubectl -n bank rollout status deploy/bank-api --timeout=180s
monitor-ui: # Grafana :3000, Prometheus :9090, API :8000
	kubectl -n monitoring port-forward svc/grafana 3000:3000 & \
	kubectl -n monitoring port-forward svc/prometheus 9090:9090 & \
	kubectl -n bank port-forward svc/bank-api 8000:80 & wait
load:    ; .venv/bin/python scripts/loadgen.py http://localhost:8000 120 0.1
chaos-on:  # inject 30% errors + 800ms latency
	kubectl -n bank set env deploy/bank-api CHAOS_ERROR_RATE=0.3 CHAOS_LATENCY_MS=800
chaos-off:
	kubectl -n bank set env deploy/bank-api CHAOS_ERROR_RATE=0 CHAOS_LATENCY_MS=0
clean:   ; kind delete cluster --name bank
