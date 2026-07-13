"""FinAlly FastAPI application entry point.

Wires together the frozen market-data subsystem, the database layer, and the
REST API. Lifespan startup:

  1. Initialize the database (lazy schema + seed).
  2. Create the shared ``PriceCache`` and market-data source, start it on the
     seeded watchlist, and register both with ``services.runtime``.
  3. Mount the SSE router (``GET /api/stream/prices``).
  4. Launch a background task that snapshots the portfolio value every 30s.

Shutdown stops the source and cancels the snapshot task. Static frontend export
(``static/``) is served for all non-``/api`` paths (tolerates a missing dir
while the frontend is still being built).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import db
from app.api import chat, health, portfolio, watchlist
from app.market import PriceCache, create_market_data_source, create_stream_router
from app.services import portfolio as portfolio_service
from app.services import runtime

logger = logging.getLogger(__name__)

SNAPSHOT_INTERVAL_SECONDS = 30

# static/ lives next to the backend package root (backend/static) at runtime.
STATIC_DIR = Path(os.environ.get("FINALLY_STATIC_DIR", Path(__file__).resolve().parent.parent / "static"))


async def _snapshot_loop(cache: PriceCache, interval: float = SNAPSHOT_INTERVAL_SECONDS) -> None:
    """Write a portfolio_snapshots row every ``interval`` seconds until cancelled."""
    while True:
        try:
            await asyncio.sleep(interval)
            cash = db.get_cash_balance()
            positions = db.list_positions()
            total = portfolio_service.compute_portfolio_value(cash, positions, cache)
            db.insert_portfolio_snapshot(total)
            logger.debug("Recorded portfolio snapshot: %.2f", total)
        except asyncio.CancelledError:
            logger.info("Snapshot loop cancelled")
            raise
        except Exception:  # noqa: BLE001 - never let the loop die on a transient error
            logger.exception("Snapshot loop iteration failed; continuing")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Database ---
    db.initialize()
    logger.info("Database initialized at %s", db.get_db_path())

    # --- Market data ---
    # The cache was created in create_app() so the SSE router could be registered
    # ahead of the catch-all static mount. Reuse that same instance here.
    cache: PriceCache = app.state.price_cache
    source = create_market_data_source(cache)
    seeded = [item.ticker for item in db.list_watchlist()]
    await source.start(seeded)
    runtime.configure(price_cache=cache, source=source)
    logger.info("Market data source started on %d tickers", len(seeded))

    # --- Background snapshot task ---
    snapshot_task = asyncio.create_task(_snapshot_loop(cache))

    try:
        yield
    finally:
        snapshot_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await snapshot_task
        await source.stop()
        runtime.reset()
        logger.info("Shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(title="FinAlly", version="0.1.0", lifespan=lifespan)

    # The shared PriceCache is built here (not in lifespan) so the SSE router can
    # be registered BEFORE the catch-all static mount below. Starlette matches
    # routes in registration order; registering the stream route after the "/"
    # mount would let the mount shadow it and serve the static 404 instead.
    # Lifespan reuses this same instance to start/stop the market-data source.
    cache = PriceCache()
    app.state.price_cache = cache

    # REST routers.
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)
    app.include_router(chat.router)

    # SSE router (GET /api/stream/prices) — must precede the static mount.
    app.include_router(create_stream_router(cache))

    # Serve the static Next.js export for all non-/api paths. Mounted last so it
    # doesn't shadow API routes. Tolerate a missing dir (frontend not built yet).
    if STATIC_DIR.is_dir():
        app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
        logger.info("Serving static frontend from %s", STATIC_DIR)
    else:
        logger.warning("Static dir %s not found; skipping static file serving", STATIC_DIR)

    return app


app = create_app()
