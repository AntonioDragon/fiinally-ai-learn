"""Shared business-logic services for FinAlly.

These services are framework-agnostic (no FastAPI imports) so both the REST
routes and the LLM chat endpoint can import and reuse them. In particular,
``trading.execute_trade`` is the *single* code path used by both manual trades
(``POST /api/portfolio/trade``) and LLM-driven trades, guaranteeing identical
validation and side effects.

Runtime dependencies (the shared ``PriceCache`` and ``MarketDataSource``) are
created at app startup and registered via ``services.runtime``. Services read
them lazily through ``runtime.get_price_cache()`` / ``runtime.get_source()``.
"""

from .errors import TradeValidationError
from .portfolio import PortfolioView, PositionView, get_portfolio_view
from .trading import TradeResult, execute_trade
from .watchlist import (
    WatchlistEntry,
    add_watchlist_entry,
    get_watchlist_entries,
    remove_watchlist_entry,
)

__all__ = [
    "TradeValidationError",
    "PortfolioView",
    "PositionView",
    "get_portfolio_view",
    "TradeResult",
    "execute_trade",
    "WatchlistEntry",
    "add_watchlist_entry",
    "get_watchlist_entries",
    "remove_watchlist_entry",
]
