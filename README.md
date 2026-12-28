# ShelfMate on K3s

A Flask + PostgreSQL reading list deployed on a two-node K3s cluster, monitored with Prometheus,
Alertmanager, the Blackbox exporter and Grafana, and redeployed by Jenkins on every push.

- `k8s/` Deployments, Services, PVC and HPA
- `monitoring/` Prometheus, alert rules, Alertmanager template, dashboard and `docker run` commands
- `Jenkinsfile` build, push and rollout
- `RESPONSE_DELAY` seconds the home page waits before responding
