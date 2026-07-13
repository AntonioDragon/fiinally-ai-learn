"""REST API routers for FinAlly.

Each module exposes a FastAPI ``router`` mounted by ``app.main``:

    - ``portfolio`` — GET /api/portfolio, POST /api/portfolio/trade,
      GET /api/portfolio/history
    - ``watchlist`` — GET/POST /api/watchlist, DELETE /api/watchlist/{ticker}
    - ``health``    — GET /api/health

The ``/api/chat`` endpoint is owned by the LLM Engineer (separate module).
"""

from . import health, portfolio, watchlist

__all__ = ["health", "portfolio", "watchlist"]
