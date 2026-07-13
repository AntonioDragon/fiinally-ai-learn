"""Tests for the watchlist service (DB + live-source sync)."""

from __future__ import annotations

import pytest

from app import db
from app.market import PriceCache
from app.services import (
    add_watchlist_entry,
    get_watchlist_entries,
    remove_watchlist_entry,
    runtime,
)


class FakeSource:
    """Records add/remove calls and mirrors cache removal like the real source."""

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
def wired(fresh_db):
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    source = FakeSource(cache)
    runtime.configure(price_cache=cache, source=source)
    yield cache, source
    runtime.reset()


def test_get_watchlist_entries_enriched_with_prices(wired):
    cache, _ = wired
    entries = get_watchlist_entries()
    tickers = {e.ticker for e in entries}
    # Seeded default watchlist is present.
    assert "AAPL" in tickers
    aapl = next(e for e in entries if e.ticker == "AAPL")
    assert aapl.price == pytest.approx(190.0)
    # A seeded ticker with no cache quote yet has None price.
    googl = next(e for e in entries if e.ticker == "GOOGL")
    assert googl.price is None


async def test_add_ticker_syncs_source_and_db(wired):
    _, source = wired
    entry = await add_watchlist_entry("pypl")
    assert entry.ticker == "PYPL"
    assert "PYPL" in source.added
    assert any(i.ticker == "PYPL" for i in db.list_watchlist())


async def test_add_ticker_idempotent(wired):
    await add_watchlist_entry("PYPL")
    await add_watchlist_entry("PYPL")
    rows = [i for i in db.list_watchlist() if i.ticker == "PYPL"]
    assert len(rows) == 1


async def test_remove_ticker_syncs_source_and_db(wired):
    cache, source = wired
    removed = await remove_watchlist_entry("aapl")
    assert removed is True
    assert "AAPL" in source.removed
    assert cache.get("AAPL") is None
    assert not any(i.ticker == "AAPL" for i in db.list_watchlist())


async def test_remove_absent_ticker_returns_false(wired):
    removed = await remove_watchlist_entry("ZZZZ")
    assert removed is False
