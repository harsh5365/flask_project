#!/bin/sh
set -eu

# Keep the broker's append-only log separate from ephemeral login tokens.
docker-entrypoint.sh redis-server --appendonly yes &
broker=$!
(
    cd /run/sessions
    exec docker-entrypoint.sh redis-server --port 0 --save "" --appendonly no \
        --unixsocket redis.sock --unixsocketperm 666
) &
sessions=$!

shutdown() {
    kill -TERM "$broker" "$sessions" 2>/dev/null || true
    wait
}

trap 'shutdown; exit 0' TERM INT
# An unexpected exit of either server makes the container unusable.
wait -n || true
shutdown
exit 1
