#!/bin/sh
set -eu
docker compose exec -T clickhouse sh -ec '
  clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" \
    --param_password="$MONITOR_PASSWORD" --multiquery < /checks/monitor.sql
'
