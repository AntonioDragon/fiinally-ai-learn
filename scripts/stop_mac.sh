#!/usr/bin/env bash
# Stop FinAlly (macOS/Linux). Idempotent: safe to re-run.
#
# Stops and removes the running container. Does NOT remove the named volume,
# so the SQLite database (portfolio, trades, chat history) persists.
set -euo pipefail

CONTAINER="finally"

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: docker is not installed or not on PATH." >&2
  exit 1
fi

if [ -n "$(docker ps -aq -f name="^${CONTAINER}$")" ]; then
  echo "Stopping and removing container '${CONTAINER}'..."
  docker rm -f "${CONTAINER}" >/dev/null
  echo "Stopped. Volume 'finally-data' preserved (your data is safe)."
else
  echo "No container named '${CONTAINER}' is running. Nothing to do."
fi
