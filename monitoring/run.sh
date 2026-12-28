#!/bin/sh
# Run on the master with sudo, after render-alertmanager.sh has written alertmanager.yml.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp "$here/prometheus.yml" "$here/alerts.yml" /opt/monitoring/

docker network create monitoring 2>/dev/null || true
docker rm -f prometheus alertmanager blackbox grafana 2>/dev/null || true

docker run -d --name blackbox --network monitoring --restart unless-stopped \
  prom/blackbox-exporter

docker run -d --name alertmanager --network monitoring --restart unless-stopped \
  --user "$(id -u jenkins):$(id -g jenkins)" -p 127.0.0.1:9093:9093 \
  -v /opt/monitoring/alertmanager:/etc/alertmanager \
  prom/alertmanager --config.file=/etc/alertmanager/alertmanager.yml --storage.path=/tmp/alertmanager

docker run -d --name prometheus --network monitoring --restart unless-stopped -p 9090:9090 \
  -v /opt/monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro \
  -v /opt/monitoring/alerts.yml:/etc/prometheus/alerts.yml:ro \
  -v prometheus-data:/prometheus \
  prom/prometheus

docker run -d --name grafana --network monitoring --restart unless-stopped -p 3000:3000 \
  --env-file /etc/grafana.env \
  -v grafana-data:/var/lib/grafana \
  grafana/grafana
