"""Shared runtime dependencies for the service layer.

The ``PriceCache`` and ``MarketDataSource`` are process-wide singletons created
once at app startup (in ``app.main``'s lifespan). This module holds references
to them so framework-agnostic services can reach them without importing FastAPI
or threading the objects through every call.

Usage
-----
At startup (``app.main`` lifespan)::

    from app.services import runtime
    runtime.configure(price_cache=cache, source=source)

Anywhere in the service layer / LLM endpoint::

    from app.services import runtime
    cache = runtime.get_price_cache()
    price = cache.get_price("AAPL")

In tests, inject a fake cache directly::

    runtime.configure(price_cache=FakeCache(), source=None)
    ...
    runtime.reset()   # tear down
"""

from __future__ import annotations

from app.market import MarketDataSource, PriceCache

_price_cache: PriceCache | None = None
_source: MarketDataSource | None = None


def configure(price_cache: PriceCache, source: MarketDataSource | None) -> None:
    """Register the shared runtime dependencies. Called once at startup.

    ``source`` may be ``None`` in unit tests that only exercise pricing/trading
    without a live market-data source.
    """
    global _price_cache, _source
    _price_cache = price_cache
    _source = source


def reset() -> None:
    """Clear registered dependencies (test teardown / shutdown)."""
    global _price_cache, _source
    _price_cache = None
    _source = None


def get_price_cache() -> PriceCache:
    """Return the shared price cache, or raise if not configured yet."""
    if _price_cache is None:
        raise RuntimeError(
            "PriceCache not configured. Call services.runtime.configure() at startup."
        )
    return _price_cache


def get_source() -> MarketDataSource | None:
    """Return the shared market-data source, or ``None`` if not configured.

    Services that keep the live stream in sync (e.g. watchlist add/remove) treat
    ``None`` as "no live source" and skip the sync step gracefully.
    """
    return _source
