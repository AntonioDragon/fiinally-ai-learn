#!/usr/bin/env bash
# One-command FinAlly E2E runner (macOS/Linux).
#
# 1. Builds the `finally` image if missing (or with --build).
# 2. Starts the app container with LLM_MOCK=true on a THROWAWAY volume so every
#    run starts from the default 10-ticker / $10k seed.
# 3. Waits for GET /api/health.
# 4. Installs Chromium for Playwright (idempotent).
# 5. Runs the Playwright specs from the host against http://localhost:8000.
# 6. Tears the container + throwaway volume down (unless --keep-up).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
CONTAINER=finally-e2e
VOLUME=finally-e2e-data
PORT=8000
BASE_URL="http://localhost:${PORT}"
BUILD=0
KEEP_UP=0
for arg in "$@"; do
  case "$arg" in
    --build) BUILD=1 ;;
    --keep-up) KEEP_UP=1 ;;
  esac
done

cleanup() {
  echo "[e2e] cleaning up container + throwaway volume..."
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  docker volume rm "$VOLUME" >/dev/null 2>&1 || true
}

on_exit() { [ "$KEEP_UP" -eq 1 ] && echo "[e2e] --keep-up: container left at $BASE_URL" || cleanup; }
trap on_exit EXIT

if [ "$BUILD" -eq 1 ] || [ -z "$(docker images -q finally 2>/dev/null)" ]; then
  echo "[e2e] building finally image..."
  docker build -t finally "$REPO"
else
  echo "[e2e] reusing existing finally image"
fi

cleanup
echo "[e2e] starting app container (LLM_MOCK=true)..."
docker run -d --name "$CONTAINER" -p "${PORT}:8000" -v "${VOLUME}:/app/db" \
  -e LLM_MOCK=true -e MASSIVE_API_KEY= finally >/dev/null

echo "[e2e] waiting for /api/health..."
healthy=0
for _ in $(seq 1 60); do
  if curl -sf "${BASE_URL}/api/health" | grep -q '"ok"'; then healthy=1; break; fi
  sleep 1
done
if [ "$healthy" -ne 1 ]; then docker logs "$CONTAINER"; echo "[e2e] app never healthy"; exit 1; fi
echo "[e2e] app healthy at $BASE_URL"

cd "$HERE"
[ -d node_modules/@playwright/test ] || { echo "[e2e] installing npm deps..."; npm install; }
echo "[e2e] ensuring Chromium is installed..."
npx playwright install --with-deps chromium || npx playwright install chromium

export E2E_BASE_URL="$BASE_URL"
echo "[e2e] running Playwright specs..."
npx playwright test
