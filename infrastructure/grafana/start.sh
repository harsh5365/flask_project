#!/bin/bash
set -eu

/run.sh &
grafana=$!
# Only the frontend mounts this socket. Do not publish Flower's control API.
env -i PATH="$PATH" HOME=/tmp FLOWER_UNAUTHENTICATED_API=true \
    celery --broker=redis://redis:6379/0 flower \
    --unix_socket=/run/flower/flower.sock --max_tasks=2000 &
flower=$!

shutdown() {
    kill -TERM "$grafana" "$flower" 2>/dev/null || true
    wait
}
trap 'shutdown; exit 0' TERM INT
wait -n || true
shutdown
exit 1
