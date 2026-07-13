#!/usr/bin/env bash
# Start FinAlly (macOS/Linux). Idempotent: safe to re-run.
#
#   ./scripts/start_mac.sh           # build image if missing, then run
#   ./scripts/start_mac.sh --build   # force a rebuild, then run
#
# Runs a single container on port 8000 with the SQLite volume mounted and the
# project .env loaded. Data persists in the named volume across restarts.
set -euo pipefail

IMAGE="finally"
CONTAINER="finally"
VOLUME="finally-data"
PORT="8000"
URL="http://localhost:${PORT}"

# Resolve the project root (this script lives in scripts/).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${ROOT_DIR}"

FORCE_BUILD=false
for arg in "$@"; do
  case "$arg" in
    --build) FORCE_BUILD=true ;;
    *) echo "Unknown argument: $arg" >&2; exit 2 ;;
  esac
done

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: docker is not installed or not on PATH." >&2
  exit 1
fi

# Ensure a .env exists (backend reads it via --env-file).
if [ ! -f .env ]; then
  echo "No .env found; creating one from .env.example."
  echo "  → Edit .env to add OPENROUTER_API_KEY (or set LLM_MOCK=true)."
  cp .env.example .env
fi

# Build the image if it is missing or a rebuild was requested.
if [ "${FORCE_BUILD}" = true ] || [ -z "$(docker images -q "${IMAGE}" 2>/dev/null)" ]; then
  echo "Building image '${IMAGE}'..."
  docker build -t "${IMAGE}" .
else
  echo "Image '${IMAGE}' already present (use --build to force a rebuild)."
fi

# Remove any existing container with our name so re-running is clean.
if [ -n "$(docker ps -aq -f name="^${CONTAINER}$")" ]; then
  echo "Removing existing container '${CONTAINER}'..."
  docker rm -f "${CONTAINER}" >/dev/null
fi

echo "Starting container '${CONTAINER}'..."
docker run -d \
  --name "${CONTAINER}" \
  -p "${PORT}:8000" \
  -v "${VOLUME}:/app/db" \
  --env-file .env \
  "${IMAGE}" >/dev/null

echo ""
echo "FinAlly is starting at: ${URL}"
echo "  Logs:  docker logs -f ${CONTAINER}"
echo "  Stop:  ./scripts/stop_mac.sh"

# Best-effort: open the browser (macOS `open`, Linux `xdg-open`).
if command -v open >/dev/null 2>&1; then
  open "${URL}" >/dev/null 2>&1 || true
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "${URL}" >/dev/null 2>&1 || true
fi
