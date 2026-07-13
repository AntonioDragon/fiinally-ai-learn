"""Fixtures for LLM chat tests: temp DB + seeded PriceCache wired to the runtime."""

from __future__ import annotations

import pytest

from app import db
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
    """Async source stub so watchlist add/remove can sync without a live simulator."""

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
def fresh_db(tmp_path, monkeypatch):
    """Throwaway seeded DB pointed at a temp file via FINALLY_DB_PATH."""
    db_path = tmp_path / "test_finally.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_path))
    db.reset_init_cache()
    db.initialize()
    yield db_path
    db.reset_init_cache()


@pytest.fixture
def cache() -> PriceCache:
    c = PriceCache()
    for ticker, price in SEED_PRICES.items():
        c.update(ticker, price)
    return c


@pytest.fixture
def wired_runtime(cache):
    """Register a seeded cache + fake source with the runtime for the test."""
    source = FakeSource(cache)
    runtime.configure(price_cache=cache, source=source)
    yield source
    runtime.reset()


@pytest.fixture
def mock_mode(monkeypatch):
    """Enable deterministic mock LLM mode."""
    monkeypatch.setenv("LLM_MOCK", "true")
    yield
