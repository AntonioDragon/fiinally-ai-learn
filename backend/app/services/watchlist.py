"""Watchlist service.

Add/remove tickers in the DB *and* keep the live market-data source's ticker
set in sync so the SSE stream starts/stops quoting them. Also exposes the
current watchlist enriched with the latest prices from the cache.

The source-sync methods are async because ``MarketDataSource.add_ticker`` /
``remove_ticker`` are coroutines. When no source is configured (unit tests),
sync is skipped gracefully.
"""

from __future__ import annotations

from dataclasses import dataclass

from app import db
from app.market import PriceCache

from . import runtime


@dataclass(frozen=True)
class WatchlistEntry:
    """A watchlist ticker enriched with its latest cached quote (if any)."""

    ticker: str
    price: float | None
    previous_price: float | None
    change: float | None
    change_percent: float | None
    direction: str | None
    added_at: str

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "price": self.price,
            "previous_price": self.previous_price,
            "change": self.change,
            "change_percent": self.change_percent,
            "direction": self.direction,
            "added_at": self.added_at,
        }


def get_watchlist_entries(
    price_cache: PriceCache | None = None,
    user_id: str = db.DEFAULT_USER_ID,
) -> list[WatchlistEntry]:
    """Return the watchlist with the latest price for each ticker from the cache."""
    cache = price_cache or runtime.get_price_cache()
    entries: list[WatchlistEntry] = []
    for item in db.list_watchlist(user_id=user_id):
        update = cache.get(item.ticker)
        if update is None:
            entries.append(
                WatchlistEntry(
                    ticker=item.ticker,
                    price=None,
                    previous_price=None,
                    change=None,
                    change_percent=None,
                    direction=None,
                    added_at=item.added_at,
                )
            )
        else:
            entries.append(
                WatchlistEntry(
                    ticker=item.ticker,
                    price=update.price,
                    previous_price=update.previous_price,
                    change=update.change,
                    change_percent=update.change_percent,
                    direction=update.direction,
                    added_at=item.added_at,
                )
            )
    return entries


async def add_watchlist_entry(
    ticker: str,
    user_id: str = db.DEFAULT_USER_ID,
) -> WatchlistEntry:
    """Add a ticker to the watchlist and start quoting it on the live source.

    Idempotent (DB layer uppercases and de-dupes). Returns the enriched entry.
    """
    if ticker is None or not str(ticker).strip():
        raise ValueError("Ticker is required.")

    item = db.add_watchlist_ticker(ticker, user_id=user_id)

    source = runtime.get_source()
    if source is not None:
        await source.add_ticker(item.ticker)

    cache = runtime.get_price_cache()
    update = cache.get(item.ticker)
    return WatchlistEntry(
        ticker=item.ticker,
        price=update.price if update else None,
        previous_price=update.previous_price if update else None,
        change=update.change if update else None,
        change_percent=update.change_percent if update else None,
        direction=update.direction if update else None,
        added_at=item.added_at,
    )


async def remove_watchlist_entry(
    ticker: str,
    user_id: str = db.DEFAULT_USER_ID,
) -> bool:
    """Remove a ticker from the watchlist and stop quoting it on the live source.

    Returns True if a row was actually deleted.
    """
    if ticker is None or not str(ticker).strip():
        raise ValueError("Ticker is required.")
    normalized = str(ticker).strip().upper()

    removed = db.remove_watchlist_ticker(normalized, user_id=user_id)

    source = runtime.get_source()
    if source is not None:
        # remove_ticker also clears the cache entry (per interface contract).
        await source.remove_ticker(normalized)

    return removed
