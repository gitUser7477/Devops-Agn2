#!/bin/bash
# Run from the monitoring folder on the master
set -e
docker network create monitoring 2>/dev/null || true
R="-d --restart unless-stopped --network monitoring"
docker run $R --name blackbox prom/blackbox-exporter
docker run $R --name alertmanager -v $PWD/alertmanager.yml:/etc/alertmanager/alertmanager.yml prom/alertmanager
docker run $R --name prometheus -p 9090:9090 -v $PWD/prometheus.yml:/etc/prometheus/prometheus.yml -v $PWD/alerts.yml:/etc/prometheus/alerts.yml -v prom-data:/prometheus prom/prometheus
docker run $R --name grafana -p 3000:3000 -v grafana-data:/var/lib/grafana grafana/grafana
