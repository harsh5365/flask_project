#!/bin/bash
set -eu

# Keep long model calls and indexing from blocking the outbox relay.
worker() {
    exec celery -A app.worker worker --hostname="$1@%h" -Q "$2" --concurrency=1 -E -l INFO
}

worker execution execution &
execution=$!
unset EXECUTION_ENCRYPTION_KEY PLATFORM_OPENAI_API_KEY PLATFORM_ANTHROPIC_API_KEY
worker maintenance maintenance,analytics,email &
maintenance=$!
worker indexing indexing &
indexing=$!

shutdown() {
    kill -TERM "$execution" "$maintenance" "$indexing" 2>/dev/null || true
    wait
}
trap 'shutdown; exit 0' TERM INT
celery -A app.worker call maintenance.models
wait -n || true
shutdown
exit 1
