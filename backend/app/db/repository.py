"""Data-access API for FinAlly.

This is the public surface other engineers import. Every function opens a
short-lived connection (connection-per-operation) and runs inside a transaction.
Functions that mutate multiple tables (e.g. :func:`record_trade`) do so
atomically — all changes commit together or none do.

All ``user_id`` parameters default to ``"default"`` (single-user model).
"""

from __future__ import annotations

import sqlite3
import uuid
from contextlib import contextmanager
from typing import Iterator

from .connection import get_connection, utcnow_iso
from .models import (
    ChatMessage,
    PortfolioSnapshot,
    Position,
    Trade,
    UserProfile,
    WatchlistItem,
)
from .schema import DEFAULT_USER_ID


class InsufficientCashError(Exception):
    """Raised when a buy would overdraw the cash balance."""


class InsufficientSharesError(Exception):
    """Raised when a sell exceeds the held quantity."""


@contextmanager
def _tx() -> Iterator[sqlite3.Connection]:
    """Open a connection and run inside a single transaction.

    Commits on clean exit, rolls back on exception, always closes.
    """
    conn = get_connection()
    try:
        with conn:  # BEGIN ... COMMIT/ROLLBACK
            yield conn
    finally:
        conn.close()


def _new_id() -> str:
    return str(uuid.uuid4())


# --------------------------------------------------------------------------- #
# User profile / cash balance
# --------------------------------------------------------------------------- #


def get_user_profile(user_id: str = DEFAULT_USER_ID) -> UserProfile | None:
    """Return the user profile row, or ``None`` if it does not exist."""
    with _tx() as conn:
        row = conn.execute(
            "SELECT id, cash_balance, created_at FROM users_profile WHERE id = ?",
            (user_id,),
        ).fetchone()
    return _row_to_profile(row) if row else None


def get_cash_balance(user_id: str = DEFAULT_USER_ID) -> float:
    """Return the user's cash balance. Raises ``KeyError`` if the user is missing."""
    with _tx() as conn:
        row = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = ?",
            (user_id,),
        ).fetchone()
    if row is None:
        raise KeyError(f"No user profile for id={user_id!r}")
    return float(row["cash_balance"])


def set_cash_balance(new_balance: float, user_id: str = DEFAULT_USER_ID) -> float:
    """Set the cash balance to an absolute value. Returns the new balance."""
    with _tx() as conn:
        cur = conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
            (new_balance, user_id),
        )
        if cur.rowcount == 0:
            raise KeyError(f"No user profile for id={user_id!r}")
    return new_balance


def adjust_cash_balance(delta: float, user_id: str = DEFAULT_USER_ID) -> float:
    """Atomically add ``delta`` (may be negative) to the cash balance.

    Returns the resulting balance. Raises :class:`InsufficientCashError` if the
    result would go negative.
    """
    with _tx() as conn:
        row = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            raise KeyError(f"No user profile for id={user_id!r}")
        new_balance = float(row["cash_balance"]) + delta
        if new_balance < 0:
            raise InsufficientCashError(
                f"Balance {row['cash_balance']} cannot absorb delta {delta}"
            )
        conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
            (new_balance, user_id),
        )
    return new_balance


# --------------------------------------------------------------------------- #
# Watchlist
# --------------------------------------------------------------------------- #


def list_watchlist(user_id: str = DEFAULT_USER_ID) -> list[WatchlistItem]:
    """Return all watchlist items for the user, ordered by insertion time."""
    with _tx() as conn:
        rows = conn.execute(
            "SELECT id, user_id, ticker, added_at FROM watchlist "
            "WHERE user_id = ? ORDER BY added_at, ticker",
            (user_id,),
        ).fetchall()
    return [_row_to_watchlist(r) for r in rows]


def add_watchlist_ticker(
    ticker: str, user_id: str = DEFAULT_USER_ID
) -> WatchlistItem:
    """Add a ticker to the watchlist (idempotent).

    If the ticker already exists for the user, the existing row is returned
    unchanged. Ticker is normalized to uppercase.
    """
    ticker = ticker.strip().upper()
    if not ticker:
        raise ValueError("ticker must be a non-empty string")
    with _tx() as conn:
        existing = conn.execute(
            "SELECT id, user_id, ticker, added_at FROM watchlist "
            "WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        ).fetchone()
        if existing:
            return _row_to_watchlist(existing)
        item = WatchlistItem(
            id=_new_id(),
            user_id=user_id,
            ticker=ticker,
            added_at=utcnow_iso(),
        )
        conn.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            (item.id, item.user_id, item.ticker, item.added_at),
        )
    return item


def remove_watchlist_ticker(ticker: str, user_id: str = DEFAULT_USER_ID) -> bool:
    """Remove a ticker from the watchlist. Returns ``True`` if a row was deleted."""
    ticker = ticker.strip().upper()
    with _tx() as conn:
        cur = conn.execute(
            "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        )
        return cur.rowcount > 0


# --------------------------------------------------------------------------- #
# Positions
# --------------------------------------------------------------------------- #


def list_positions(user_id: str = DEFAULT_USER_ID) -> list[Position]:
    """Return all positions for the user, ordered by ticker."""
    with _tx() as conn:
        rows = conn.execute(
            "SELECT id, user_id, ticker, quantity, avg_cost, updated_at "
            "FROM positions WHERE user_id = ? ORDER BY ticker",
            (user_id,),
        ).fetchall()
    return [_row_to_position(r) for r in rows]


def get_position(ticker: str, user_id: str = DEFAULT_USER_ID) -> Position | None:
    """Return the position for a ticker, or ``None`` if none is held."""
    ticker = ticker.strip().upper()
    with _tx() as conn:
        row = conn.execute(
            "SELECT id, user_id, ticker, quantity, avg_cost, updated_at "
            "FROM positions WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        ).fetchone()
    return _row_to_position(row) if row else None


def upsert_position(
    ticker: str,
    quantity: float,
    avg_cost: float,
    user_id: str = DEFAULT_USER_ID,
) -> Position:
    """Insert or update a position to the given absolute quantity and avg_cost.

    This is a low-level primitive. Trade orchestration should prefer
    :func:`record_trade`, which computes quantity/avg_cost and updates cash
    atomically.
    """
    ticker = ticker.strip().upper()
    now = utcnow_iso()
    with _tx() as conn:
        pos = _upsert_position_conn(conn, ticker, quantity, avg_cost, now, user_id)
    return pos


def delete_position(ticker: str, user_id: str = DEFAULT_USER_ID) -> bool:
    """Delete a position row. Returns ``True`` if a row was deleted."""
    ticker = ticker.strip().upper()
    with _tx() as conn:
        cur = conn.execute(
            "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        )
        return cur.rowcount > 0


# --------------------------------------------------------------------------- #
# Trades (append-only) + atomic trade execution
# --------------------------------------------------------------------------- #


def insert_trade(
    ticker: str,
    side: str,
    quantity: float,
    price: float,
    user_id: str = DEFAULT_USER_ID,
) -> Trade:
    """Append a single trade row to the log (no cash/position side effects).

    Low-level primitive. Prefer :func:`record_trade` for a full atomic execution.
    """
    trade = _build_trade(ticker, side, quantity, price, user_id)
    with _tx() as conn:
        _insert_trade_conn(conn, trade)
    return trade


def list_trades(
    user_id: str = DEFAULT_USER_ID, limit: int | None = None
) -> list[Trade]:
    """Return trades newest-first, optionally limited to ``limit`` rows."""
    sql = (
        "SELECT id, user_id, ticker, side, quantity, price, executed_at "
        "FROM trades WHERE user_id = ? ORDER BY executed_at DESC, rowid DESC"
    )
    params: tuple = (user_id,)
    if limit is not None:
        sql += " LIMIT ?"
        params = (user_id, limit)
    with _tx() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_trade(r) for r in rows]


def record_trade(
    ticker: str,
    side: str,
    quantity: float,
    price: float,
    user_id: str = DEFAULT_USER_ID,
) -> tuple[Trade, Position | None, float]:
    """Execute a trade atomically: log it, update the position, and adjust cash.

    A buy debits ``quantity * price`` from cash and increases the position
    (recomputing weighted-average cost). A sell credits cash and decreases the
    position (removing the row when quantity hits zero). All three effects
    commit together or roll back together.

    Returns ``(trade, position_or_none, new_cash_balance)`` where ``position``
    is ``None`` if the position was fully closed by a sell.

    Raises:
        ValueError: invalid side, non-positive quantity/price.
        InsufficientCashError: buy exceeds available cash.
        InsufficientSharesError: sell exceeds held quantity.
        KeyError: user profile missing.
    """
    side = side.strip().lower()
    ticker = ticker.strip().upper()
    if side not in ("buy", "sell"):
        raise ValueError(f"side must be 'buy' or 'sell', got {side!r}")
    if quantity <= 0:
        raise ValueError(f"quantity must be positive, got {quantity}")
    if price <= 0:
        raise ValueError(f"price must be positive, got {price}")

    cost = quantity * price
    now = utcnow_iso()

    with _tx() as conn:
        profile = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = ?",
            (user_id,),
        ).fetchone()
        if profile is None:
            raise KeyError(f"No user profile for id={user_id!r}")
        cash = float(profile["cash_balance"])

        existing = conn.execute(
            "SELECT id, user_id, ticker, quantity, avg_cost, updated_at "
            "FROM positions WHERE user_id = ? AND ticker = ?",
            (user_id, ticker),
        ).fetchone()
        held_qty = float(existing["quantity"]) if existing else 0.0
        held_cost = float(existing["avg_cost"]) if existing else 0.0

        if side == "buy":
            if cost > cash:
                raise InsufficientCashError(
                    f"Buy costs {cost:.2f} but only {cash:.2f} available"
                )
            new_cash = cash - cost
            new_qty = held_qty + quantity
            # Weighted-average cost across old and new shares.
            new_avg = (
                ((held_qty * held_cost) + cost) / new_qty if new_qty > 0 else 0.0
            )
            position = _upsert_position_conn(
                conn, ticker, new_qty, new_avg, now, user_id
            )
        else:  # sell
            if quantity > held_qty:
                raise InsufficientSharesError(
                    f"Sell {quantity} exceeds held {held_qty} of {ticker}"
                )
            new_cash = cash + cost
            new_qty = held_qty - quantity
            if new_qty <= 1e-12:  # fully closed (guard float dust)
                conn.execute(
                    "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
                    (user_id, ticker),
                )
                position = None
            else:
                # avg_cost is unchanged on a sell.
                position = _upsert_position_conn(
                    conn, ticker, new_qty, held_cost, now, user_id
                )

        conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
            (new_cash, user_id),
        )

        trade = _build_trade(ticker, side, quantity, price, user_id, executed_at=now)
        _insert_trade_conn(conn, trade)

    return trade, position, new_cash


# --------------------------------------------------------------------------- #
# Portfolio snapshots
# --------------------------------------------------------------------------- #


def insert_portfolio_snapshot(
    total_value: float, user_id: str = DEFAULT_USER_ID
) -> PortfolioSnapshot:
    """Append a portfolio value snapshot."""
    snap = PortfolioSnapshot(
        id=_new_id(),
        user_id=user_id,
        total_value=total_value,
        recorded_at=utcnow_iso(),
    )
    with _tx() as conn:
        conn.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (snap.id, snap.user_id, snap.total_value, snap.recorded_at),
        )
    return snap


def list_portfolio_snapshots(
    user_id: str = DEFAULT_USER_ID, limit: int | None = None
) -> list[PortfolioSnapshot]:
    """Return snapshots oldest-first (chart order), optionally limited.

    When ``limit`` is set, the most recent ``limit`` snapshots are returned,
    still in chronological (oldest-first) order.
    """
    with _tx() as conn:
        if limit is not None:
            rows = conn.execute(
                "SELECT id, user_id, total_value, recorded_at FROM ("
                "  SELECT id, user_id, total_value, recorded_at, rowid FROM portfolio_snapshots "
                "  WHERE user_id = ? ORDER BY recorded_at DESC, rowid DESC LIMIT ?"
                ") ORDER BY recorded_at ASC, rowid ASC",
                (user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, user_id, total_value, recorded_at FROM portfolio_snapshots "
                "WHERE user_id = ? ORDER BY recorded_at ASC, rowid ASC",
                (user_id,),
            ).fetchall()
    return [_row_to_snapshot(r) for r in rows]


# --------------------------------------------------------------------------- #
# Chat messages
# --------------------------------------------------------------------------- #


def insert_chat_message(
    role: str,
    content: str,
    actions: str | None = None,
    user_id: str = DEFAULT_USER_ID,
) -> ChatMessage:
    """Append a chat message. ``actions`` is a JSON string or ``None``."""
    role = role.strip().lower()
    if role not in ("user", "assistant"):
        raise ValueError(f"role must be 'user' or 'assistant', got {role!r}")
    msg = ChatMessage(
        id=_new_id(),
        user_id=user_id,
        role=role,
        content=content,
        actions=actions,
        created_at=utcnow_iso(),
    )
    with _tx() as conn:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (msg.id, msg.user_id, msg.role, msg.content, msg.actions, msg.created_at),
        )
    return msg


def list_chat_messages(
    user_id: str = DEFAULT_USER_ID, limit: int | None = None
) -> list[ChatMessage]:
    """Return chat messages oldest-first (conversation order), optionally limited.

    When ``limit`` is set, the most recent ``limit`` messages are returned,
    still in chronological (oldest-first) order — ideal for building an LLM
    context window from recent history.
    """
    with _tx() as conn:
        if limit is not None:
            rows = conn.execute(
                "SELECT id, user_id, role, content, actions, created_at FROM ("
                "  SELECT id, user_id, role, content, actions, created_at, rowid "
                "  FROM chat_messages WHERE user_id = ? "
                "  ORDER BY created_at DESC, rowid DESC LIMIT ?"
                ") ORDER BY created_at ASC, rowid ASC",
                (user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, user_id, role, content, actions, created_at FROM chat_messages "
                "WHERE user_id = ? ORDER BY created_at ASC, rowid ASC",
                (user_id,),
            ).fetchall()
    return [_row_to_chat(r) for r in rows]


# --------------------------------------------------------------------------- #
# Internal helpers (operate on a caller-owned connection)
# --------------------------------------------------------------------------- #


def _upsert_position_conn(
    conn: sqlite3.Connection,
    ticker: str,
    quantity: float,
    avg_cost: float,
    now: str,
    user_id: str,
) -> Position:
    """Upsert a position within an existing transaction; return the row."""
    row = conn.execute(
        "SELECT id FROM positions WHERE user_id = ? AND ticker = ?",
        (user_id, ticker),
    ).fetchone()
    if row:
        pos_id = row["id"]
        conn.execute(
            "UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? "
            "WHERE id = ?",
            (quantity, avg_cost, now, pos_id),
        )
    else:
        pos_id = _new_id()
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (pos_id, user_id, ticker, quantity, avg_cost, now),
        )
    return Position(
        id=pos_id,
        user_id=user_id,
        ticker=ticker,
        quantity=quantity,
        avg_cost=avg_cost,
        updated_at=now,
    )


def _build_trade(
    ticker: str,
    side: str,
    quantity: float,
    price: float,
    user_id: str,
    executed_at: str | None = None,
) -> Trade:
    return Trade(
        id=_new_id(),
        user_id=user_id,
        ticker=ticker.strip().upper(),
        side=side.strip().lower(),
        quantity=quantity,
        price=price,
        executed_at=executed_at or utcnow_iso(),
    )


def _insert_trade_conn(conn: sqlite3.Connection, trade: Trade) -> None:
    conn.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            trade.id,
            trade.user_id,
            trade.ticker,
            trade.side,
            trade.quantity,
            trade.price,
            trade.executed_at,
        ),
    )


# --------------------------------------------------------------------------- #
# Row -> model converters
# --------------------------------------------------------------------------- #


def _row_to_profile(row: sqlite3.Row) -> UserProfile:
    return UserProfile(
        id=row["id"],
        cash_balance=float(row["cash_balance"]),
        created_at=row["created_at"],
    )


def _row_to_watchlist(row: sqlite3.Row) -> WatchlistItem:
    return WatchlistItem(
        id=row["id"],
        user_id=row["user_id"],
        ticker=row["ticker"],
        added_at=row["added_at"],
    )


def _row_to_position(row: sqlite3.Row) -> Position:
    return Position(
        id=row["id"],
        user_id=row["user_id"],
        ticker=row["ticker"],
        quantity=float(row["quantity"]),
        avg_cost=float(row["avg_cost"]),
        updated_at=row["updated_at"],
    )


def _row_to_trade(row: sqlite3.Row) -> Trade:
    return Trade(
        id=row["id"],
        user_id=row["user_id"],
        ticker=row["ticker"],
        side=row["side"],
        quantity=float(row["quantity"]),
        price=float(row["price"]),
        executed_at=row["executed_at"],
    )


def _row_to_snapshot(row: sqlite3.Row) -> PortfolioSnapshot:
    return PortfolioSnapshot(
        id=row["id"],
        user_id=row["user_id"],
        total_value=float(row["total_value"]),
        recorded_at=row["recorded_at"],
    )


def _row_to_chat(row: sqlite3.Row) -> ChatMessage:
    return ChatMessage(
        id=row["id"],
        user_id=row["user_id"],
        role=row["role"],
        content=row["content"],
        actions=row["actions"],
        created_at=row["created_at"],
    )
