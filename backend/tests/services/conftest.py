"""Fixtures for service-layer tests: temp DB + a seeded real PriceCache."""

from __future__ import annotations

import pytest

from app import db
from app.market import PriceCache
from app.services import runtime

# Realistic seed prices for tickers used across service tests.
SEED_PRICES = {
    "AAPL": 190.0,
    "GOOGL": 175.0,
    "MSFT": 420.0,
    "TSLA": 250.0,
}


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    """Point the DB at a throwaway file, initialized and seeded."""
    db_path = tmp_path / "test_finally.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_path))
    db.reset_init_cache()
    db.initialize()
    yield db_path
    db.reset_init_cache()


@pytest.fixture
def cache() -> PriceCache:
    """A real PriceCache pre-seeded with prices for the common test tickers."""
    c = PriceCache()
    for ticker, price in SEED_PRICES.items():
        c.update(ticker, price)
    return c


@pytest.fixture
def wired_runtime(cache):
    """Register the seeded cache with the runtime (no live source in unit tests)."""
    runtime.configure(price_cache=cache, source=None)
    yield cache
    runtime.reset()
