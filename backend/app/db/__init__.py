"""Database subsystem for FinAlly.

Lazy-initialized SQLite persistence with a clean, typed data-access API. Import
the functions you need directly from ``app.db``.

Quick start
-----------
    from app import db

    db.initialize()                      # optional; happens lazily on first call
    balance = db.get_cash_balance()
    db.add_watchlist_ticker("PYPL")
    trade, position, cash = db.record_trade("AAPL", "buy", 10, 190.0)

Concurrency: connection-per-operation, WAL mode, one init lock. See
``app/db/connection.py`` for details. The DB path is configurable via the
``FINALLY_DB_PATH`` env var (default ``<project-root>/db/finally.db``).
"""

from .connection import (
    get_connection,
    get_db_path,
    initialize,
    reset_init_cache,
    utcnow_iso,
)
from .models import (
    ChatMessage,
    PortfolioSnapshot,
    Position,
    Trade,
    UserProfile,
    WatchlistItem,
)
from .repository import (
    InsufficientCashError,
    InsufficientSharesError,
    add_watchlist_ticker,
    adjust_cash_balance,
    delete_position,
    get_cash_balance,
    get_position,
    get_user_profile,
    insert_chat_message,
    insert_portfolio_snapshot,
    insert_trade,
    list_chat_messages,
    list_portfolio_snapshots,
    list_positions,
    list_trades,
    list_watchlist,
    record_trade,
    remove_watchlist_ticker,
    set_cash_balance,
    upsert_position,
)
from .schema import (
    DEFAULT_CASH_BALANCE,
    DEFAULT_USER_ID,
    DEFAULT_WATCHLIST,
)

__all__ = [
    # connection / lifecycle
    "initialize",
    "get_connection",
    "get_db_path",
    "reset_init_cache",
    "utcnow_iso",
    # models
    "UserProfile",
    "WatchlistItem",
    "Position",
    "Trade",
    "PortfolioSnapshot",
    "ChatMessage",
    # errors
    "InsufficientCashError",
    "InsufficientSharesError",
    # user / cash
    "get_user_profile",
    "get_cash_balance",
    "set_cash_balance",
    "adjust_cash_balance",
    # watchlist
    "list_watchlist",
    "add_watchlist_ticker",
    "remove_watchlist_ticker",
    # positions
    "list_positions",
    "get_position",
    "upsert_position",
    "delete_position",
    # trades
    "insert_trade",
    "list_trades",
    "record_trade",
    # snapshots
    "insert_portfolio_snapshot",
    "list_portfolio_snapshots",
    # chat
    "insert_chat_message",
    "list_chat_messages",
    # seed constants
    "DEFAULT_USER_ID",
    "DEFAULT_CASH_BALANCE",
    "DEFAULT_WATCHLIST",
]
