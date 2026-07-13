# DEVOPS_READY — Docker Packaging & Run Tooling (Phase 4)

Status: **READY**. The multi-stage image builds end-to-end, runs on a single
port, serves the SPA and all REST + SSE routes, streams live prices, and
persists SQLite across restarts via a named volume. All checks green.

> ℹ️ During packaging DevOps found and reported an SSE route-shadowing bug in
> `backend/app/main.py` (`GET /api/stream/prices` returned the static 404 page).
> The Backend Engineer **fixed it** (SSE router now registered before the static
> catch-all mount). The image was rebuilt and the stream verified working. The
> issue note `planning/DEVOPS_ISSUE_SSE_ROUTE_ORDER.md` is retained for history;
> no further action needed.

## Files delivered

| File | Purpose |
|---|---|
| `Dockerfile` | Multi-stage: Node 20 builds the Next.js export → Python 3.12 runs FastAPI via uv, embeds the export, serves :8000 |
| `.dockerignore` | Keeps node_modules/.next/out/__pycache__/.venv/db/*.db/.git/test out of the build context |
| `docker-compose.yml` | Convenience wrapper: builds the image, `finally-data` volume → `/app/db`, `8000:8000`, `env_file: .env` |
| `.env.example` | Committed template: `OPENROUTER_API_KEY=`, `MASSIVE_API_KEY=`, `LLM_MOCK=false` |
| `scripts/start_mac.sh` / `stop_mac.sh` | Bash start/stop (macOS/Linux), idempotent |
| `scripts/start_windows.ps1` / `stop_windows.ps1` | PowerShell equivalents, idempotent |

## Build & run

### The canonical `docker run` (per PLAN.md §11)

```bash
docker build -t finally .
docker run -d --name finally -p 8000:8000 -v finally-data:/app/db --env-file .env finally
# open http://localhost:8000
```

### Via the scripts (recommended — idempotent, auto-creates .env from example)

```bash
# macOS / Linux
./scripts/start_mac.sh            # build if missing, run, open browser
./scripts/start_mac.sh --build    # force rebuild
./scripts/stop_mac.sh             # stop + remove container, KEEP the volume

# Windows PowerShell
.\scripts\start_windows.ps1
.\scripts\start_windows.ps1 -Build
.\scripts\stop_windows.ps1
```

Both start scripts: create `.env` from `.env.example` if missing, build the
image when absent (or on `--build`/`-Build`), remove any existing `finally`
container first (idempotent), run with the volume + port + `--env-file .env`,
print the URL, and best-effort open the browser. Stop scripts remove the
container but **never** the volume.

### Via compose

```bash
docker compose up --build       # requires a .env in the project root
docker compose down             # stops; volume finally-data persists
```

## How the pieces line up

- **Static export path:** the Dockerfile copies Stage-1 `frontend/out` into
  `/app/static`. `backend/app/main.py` mounts `StaticFiles` from
  `<backend root>/static` (== `/app/static`), so the SPA serves at `/`.
- **DB path:** the image sets `FINALLY_DB_PATH=/app/db/finally.db`. This is
  **required** — the app's default path resolves relative to the source tree
  (`parents[3]/db`), which is `/db` inside the container, *not* the mounted
  `/app/db`. The env var pins it onto the volume. Do not remove it.
- **Volume:** `finally-data` → `/app/db`. The SQLite file (WAL-mode) lives here
  and survives `stop`/`down`/restart.
- **Env:** `--env-file .env` / compose `env_file`. Empty `MASSIVE_API_KEY` →
  built-in simulator. `LLM_MOCK=true` → deterministic mock LLM (no key needed).

## Verification performed (Docker 29.5.3, Windows + Linux engine)

| Check | Result |
|---|---|
| `docker build -t finally .` | ✅ succeeds end-to-end (npm ci + build, uv sync frozen, bytecode compiled) |
| Image size | 669 MB; no Playwright/browser deps baked in |
| `GET /api/health` | ✅ `{"status":"ok"}` |
| `GET /` (SPA) | ✅ 200 text/html, full FinAlly terminal markup, `/_next/*` assets referenced |
| `GET /api/portfolio` | ✅ 200 JSON |
| `POST /api/portfolio/trade` (buy 3 AAPL) | ✅ cash 10000 → 9445.66, position created |
| Volume persistence (stop → rm → run same volume) | ✅ 3 AAPL + cash 9445.66 survived the restart |
| `GET /api/stream/prices` (SSE) | ✅ 200 text/event-stream, `data:` frames for all 10 tickers ~every 500ms (after backend fix + rebuild) |

## Notes for the Integration Tester (building `test/docker-compose.test.yml`)

- **Reuse this image.** Build once (`image: finally`, `build: { context: .., dockerfile: Dockerfile }`
  from `test/`) or `docker build -t finally .` first, then reference `image: finally`.
- **Set `LLM_MOCK=true`** in the app service env for deterministic, network-free
  chat. Mock trade/watchlist grammar is documented in `planning/LLM_READY.md`
  (e.g. `buy 10 AAPL`, `add PYPL to watchlist`).
- **`MASSIVE_API_KEY` unset** → simulator; prices tick ~every 500ms. No API key
  needed for E2E.
- **Port:** the app listens on `8000` inside the container. Map it or address the
  service by name from the Playwright container on `:8000`.
- **DB isolation:** for a clean-slate E2E run, use a throwaway/anonymous volume
  (or a per-run named volume you `docker volume rm` after), since `/app/db` is
  persistent by design. Point it at `/app/db`. Optionally override
  `FINALLY_DB_PATH` if you want the DB elsewhere.
- **Health gate:** wait on `GET /api/health` → `{"status":"ok"}` before driving
  the browser; the DB initializes lazily on the first request/startup.
- **Keep browser deps in `test/`** — the production image intentionally has none.
- **SSE works** — `GET /api/stream/prices` streams `data:` frames for all
  tickers ~every 500ms. Live-price / sparkline / connection-dot scenarios are
  testable, alongside watchlist CRUD, buy/sell, portfolio viz, and mocked chat.

## Gotchas

- The build context excludes `db/*.db` and `node_modules` via `.dockerignore` —
  keep it that way; a stray local `frontend/node_modules` would otherwise bloat
  the context and can shadow the clean `npm ci` install.
- `backend/README.md` is re-included in `.dockerignore` (`!backend/README.md`)
  because `pyproject.toml`'s `readme` field references it; `uv sync` fails
  without it.
- Docker Desktop's Linux engine must be running before `docker build`.
