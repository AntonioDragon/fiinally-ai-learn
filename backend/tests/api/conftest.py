"""Fixtures for API route tests.

Builds a FastAPI app from the real routers but wires the service runtime to a
seeded in-memory PriceCache with NO live market-data source — so tests are
deterministic and don't start the simulator background task.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import db
from app.api import health, portfolio, watchlist
from app.market import PriceCache
from app.services import runtime

SEED_PRICES = {
    "AAPL": 190.0,
    "GOOGL": 175.0,
    "MSFT": 420.0,
    "TSLA": 250.0,
    "NVDA": 120.0,
}


class FakeSource:
    """Minimal async source stub so watchlist add/remove can sync in tests."""

    def __init__(self, cache: PriceCache) -> None:
        self.cache = cache
        self.added: list[str] = []
        self.removed: list[str] = []

    async def add_ticker(self, ticker: str) -> None:
        self.added.append(ticker)

    async def remove_ticker(self, ticker: str) -> None:
        self.removed.append(ticker)
        self.cache.remove(ticker)


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_finally.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_path))
    db.reset_init_cache()
    db.initialize()

    cache = PriceCache()
    for ticker, price in SEED_PRICES.items():
        cache.update(ticker, price)
    source = FakeSource(cache)
    runtime.configure(price_cache=cache, source=source)

    app = FastAPI()
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)

    with TestClient(app) as c:
        c.cache = cache  # expose for assertions/manipulation
        c.source = source
        yield c

    runtime.reset()
    db.reset_init_cache()
