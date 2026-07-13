# DEVOPS ISSUE — `/api/stream/prices` shadowed by the static mount

**Reporter:** DevOps Engineer (Phase 4)
**Owner:** Backend Engineer (owns `backend/app/main.py`)
**Severity:** High — the SSE price stream is unreachable in the packaged app; the
frontend watchlist/sparklines/flash animations will never receive live prices.
**Status:** OPEN — needs an app-code fix. NOT a packaging/path problem (I did not
work around it in the Dockerfile per the rules of engagement).

## Symptom

In the built container, every REST route works and the SPA serves, but:

```
GET /api/health          → 200 application/json   ✅
GET /api/portfolio       → 200 application/json   ✅
GET /                    → 200 text/html (SPA)     ✅
GET /api/stream/prices   → 404 text/html  ❌  (returns the Next.js static 404 page)
```

## Root cause — route registration order

`create_app()` mounts the static export as a **catch-all at `/`**:

```python
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
```

The SSE router is added later, inside the **lifespan startup**, after the cache
is created:

```python
# lifespan():
app.include_router(create_stream_router(cache))   # runs AFTER create_app()
```

Starlette matches routes in registration order. Dumping the route table after
startup confirms the ordering:

```
12  Mount                     ""            # StaticFiles at /  (catch-all)
13  APIRoute  /api/stream/prices            # SSE — never reached
```

The `Mount` at `/` matches `/api/stream/prices` first and serves the static 404,
so the SSE route at index 13 is dead. (The other `/api/*` routers are registered
in `create_app()` *before* the mount, which is why they still work.)

## Suggested fix (Backend Engineer)

Register the SSE route **before** the static mount. Two clean options:

1. **Mount static last, after lifespan setup won't work** — lifespan runs after
   app construction, so the cleanest fix is to create the `PriceCache` in
   `create_app()` (or a module-level singleton), include the stream router there
   **before** `app.mount("/", …)`, and have lifespan just `start()`/`stop()` the
   source against that same cache.

2. **Keep the mount but exclude `/api`** — give the SSE router an explicit route
   in `create_app()` that delegates to the cache once it's ready, or move the
   static mount behind an `/api`-aware fallback (e.g. a catch-all GET handler
   that 404s JSON for `/api/*` and serves static otherwise), registered last.

Option 1 matches the existing structure best: the stream router only needs the
cache reference, which can be constructed at app-build time.

## How to reproduce

```bash
docker build -t finally .
docker run -d --name finally-test -p 8000:8000 -e LLM_MOCK=true -v finally-data:/app/db finally
curl -s -o /dev/null -w "%{http_code} %{content_type}\n" http://localhost:8000/api/stream/prices
# → 404 text/html   (expected: 200 text/event-stream)
```

Route-table dump:

```bash
docker exec finally-test python -c "
import asyncio
from app.main import app
async def main():
    async with app.router.lifespan_context(app):
        for i, r in enumerate(app.routes):
            print(i, type(r).__name__, getattr(r, 'path', ''))
asyncio.run(main())"
```

## Verification once fixed

`curl -N --max-time 6 http://localhost:8000/api/stream/prices` should emit
`data: {...}` lines with `content_type: text/event-stream`. The packaging is
otherwise green and needs no changes.
