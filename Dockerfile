# syntax=docker/dockerfile:1

# ─────────────────────────────────────────────────────────────────────────────
# FinAlly — multi-stage build
#   Stage 1 (Node): build the Next.js static export (frontend/out)
#   Stage 2 (Python): install backend via uv, embed the export, serve on :8000
# One container, one port. FastAPI serves /api/* and the SPA from /app/static.
# ─────────────────────────────────────────────────────────────────────────────

# ── Stage 1: frontend static export ──────────────────────────────────────────
FROM node:20-slim AS frontend

WORKDIR /frontend

# Install deps first (cached unless the lockfile/manifest changes).
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# Build the static export → /frontend/out
COPY frontend/ ./
RUN npm run build


# ── Stage 2: backend runtime ─────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# uv: fast, reproducible Python project management. Copied from the official
# distroless image — no curl/build toolchain needed in our image.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    # Persisted SQLite lives on the mounted volume, not the ephemeral layer.
    FINALLY_DB_PATH=/app/db/finally.db

WORKDIR /app

# Sync dependencies from the frozen lockfile first (cached unless deps change).
# No source yet → --no-install-project so only third-party deps land in the layer.
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# Application source.
COPY backend/ ./

# Install the project itself into the environment (fast; deps already present).
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# Embed the frontend export where main.py's StaticFiles mount expects it
# (backend root / static == /app/static).
COPY --from=frontend /frontend/out ./static

# Runtime volume mount target for the SQLite database.
RUN mkdir -p /app/db

EXPOSE 8000

# Serve the FastAPI app (REST + SSE + static SPA) on all interfaces.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
