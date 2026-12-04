#!/usr/bin/env bash
# Builds ConfigMaps from monitoring/ files and writes k8s/30-monitoring.yaml
set -euo pipefail
cd "$(dirname "$0")/.."
out=k8s/30-monitoring.yaml
{
cat <<'YAML'
apiVersion: v1
kind: ConfigMap
metadata: {name: prometheus-config, namespace: monitoring}
data:
  prometheus.yml: |
    global: {scrape_interval: 5s, evaluation_interval: 5s}
    rule_files: [/etc/prometheus/alerts.yml]
    scrape_configs:
      - job_name: bank-api
        kubernetes_sd_configs:
          - {role: endpoints, namespaces: {names: [bank]}}
        relabel_configs:
          - {source_labels: [__meta_kubernetes_service_name], regex: bank-api, action: keep}
          - {source_labels: [__meta_kubernetes_endpoint_port_name], regex: http, action: keep}
          - {source_labels: [__meta_kubernetes_pod_name], target_label: pod}
  alerts.yml: |
YAML
sed 's/^/    /' monitoring/alerts.yml
cat <<'YAML'
---
apiVersion: v1
kind: ServiceAccount
metadata: {name: prometheus, namespace: monitoring}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: prometheus-discovery}
rules:
  - apiGroups: [""]
    resources: [endpoints, services, pods]
    verbs: [get, list, watch]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata: {name: prometheus-discovery}
roleRef: {apiGroup: rbac.authorization.k8s.io, kind: ClusterRole, name: prometheus-discovery}
subjects: [{kind: ServiceAccount, name: prometheus, namespace: monitoring}]
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: prometheus, namespace: monitoring}
spec:
  replicas: 1
  selector: {matchLabels: {app: prometheus}}
  template:
    metadata: {labels: {app: prometheus}}
    spec:
      serviceAccountName: prometheus
      containers:
        - name: prometheus
          image: prom/prometheus:v2.55.1
          args: ["--config.file=/etc/prometheus/prometheus.yml"]
          ports: [{containerPort: 9090}]
          volumeMounts: [{name: cfg, mountPath: /etc/prometheus}]
      volumes: [{name: cfg, configMap: {name: prometheus-config}}]
---
apiVersion: v1
kind: Service
metadata: {name: prometheus, namespace: monitoring}
spec:
  selector: {app: prometheus}
  ports: [{port: 9090}]
---
apiVersion: v1
kind: ConfigMap
metadata: {name: grafana-provisioning, namespace: monitoring}
data:
  datasource.yml: |
    apiVersion: 1
    datasources:
      - {name: Prometheus, type: prometheus, uid: prom, access: proxy, url: "http://prometheus:9090", isDefault: true}
  dashboards.yml: |
    apiVersion: 1
    providers:
      - {name: bank, type: file, options: {path: /var/lib/grafana/dashboards}}
---
apiVersion: v1
kind: ConfigMap
metadata: {name: grafana-dashboards, namespace: monitoring}
data:
  bank-dashboard.json: |
YAML
sed 's/^/    /' monitoring/grafana/bank-dashboard.json; echo
cat <<'YAML'
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: grafana, namespace: monitoring}
spec:
  replicas: 1
  selector: {matchLabels: {app: grafana}}
  template:
    metadata: {labels: {app: grafana}}
    spec:
      containers:
        - name: grafana
          image: grafana/grafana:11.4.0
          env:
            - {name: GF_AUTH_ANONYMOUS_ENABLED, value: "true"}
            - {name: GF_AUTH_ANONYMOUS_ORG_ROLE, value: Admin}
          ports: [{containerPort: 3000}]
          volumeMounts:
            - {name: prov-ds, mountPath: /etc/grafana/provisioning/datasources/datasource.yml, subPath: datasource.yml}
            - {name: prov-db, mountPath: /etc/grafana/provisioning/dashboards/dashboards.yml, subPath: dashboards.yml}
            - {name: dash, mountPath: /var/lib/grafana/dashboards}
      volumes:
        - {name: prov-ds, configMap: {name: grafana-provisioning}}
        - {name: prov-db, configMap: {name: grafana-provisioning}}
        - {name: dash, configMap: {name: grafana-dashboards}}
---
apiVersion: v1
kind: Service
metadata: {name: grafana, namespace: monitoring}
spec:
  selector: {app: grafana}
  ports: [{port: 3000}]
YAML
} > "$out"
echo "wrote $out"
