#!/bin/sh
set -eu
cd "$(dirname "$0")"

# Compose needs the completed jobs until their dependent services have started.
docker compose up -d --build --wait
docker compose rm -f directory models reporting
