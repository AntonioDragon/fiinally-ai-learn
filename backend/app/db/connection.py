"""Connection management and lazy initialization for the FinAlly SQLite database.

Concurrency model
-----------------
The app is async (FastAPI) and runs background tasks (market poller, snapshot
recorder). To stay safe we use **connection-per-operation**: every data-access
call opens a short-lived ``sqlite3.Connection`` via :func:`get_connection`,
does its work inside a transaction, and closes it. SQLite handles cross-thread
concurrency at the file level, and we enable **WAL** mode so readers never block
the single writer.

A module-level lock (:data:`_INIT_LOCK`) guards the one-time lazy schema
creation + seed so concurrent first-callers cannot double-seed.

Configuration
-------------
The DB path is read from the ``FINALLY_DB_PATH`` environment variable, defaulting
to ``<project-root>/db/finally.db`` (which maps to ``/app/db/finally.db`` in the
container volume).
"""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .schema import (
    DEFAULT_CASH_BALANCE,
    DEFAULT_USER_ID,
    DEFAULT_WATCHLIST,
    REQUIRED_TABLES,
    SCHEMA_SQL,
)

_ENV_DB_PATH = "FINALLY_DB_PATH"

# backend/app/db/connection.py -> project root is four parents up.
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_DB_PATH = _PROJECT_ROOT / "db" / "finally.db"

# Guards lazy init so only one thread creates + seeds the schema.
_INIT_LOCK = threading.Lock()

# Tracks the path we last initialized, so tests that switch FINALLY_DB_PATH
# re-run initialization for the new file.
_initialized_path: str | None = None


def utcnow_iso() -> str:
    """Return the current UTC time as an ISO-8601 string (seconds precision)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_db_path() -> Path:
    """Resolve the configured SQLite file path.

    Reads ``FINALLY_DB_PATH`` at call time (not import time) so tests and the
    container runtime can override it via environment.
    """
    raw = os.environ.get(_ENV_DB_PATH)
    return Path(raw).expanduser() if raw else _DEFAULT_DB_PATH


def _connect(path: Path) -> sqlite3.Connection:
    """Open a tuned connection to ``path`` (row factory, WAL, foreign keys)."""
    conn = sqlite3.connect(
        str(path),
        # Allow use from the thread that opened it; we never share a single
        # connection across threads (connection-per-operation), so this is safe.
        check_same_thread=True,
        timeout=30.0,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def _tables_present(conn: sqlite3.Connection) -> bool:
    """True if every required table already exists in the database."""
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    existing = {r["name"] for r in rows}
    return all(table in existing for table in REQUIRED_TABLES)


def _create_and_seed(conn: sqlite3.Connection) -> None:
    """Create the schema and seed default data inside a single transaction."""
    with conn:  # atomic: commits on success, rolls back on exception
        conn.executescript(SCHEMA_SQL)

        now = utcnow_iso()
        # Seed the single default user profile (idempotent).
        conn.execute(
            "INSERT OR IGNORE INTO users_profile (id, cash_balance, created_at) "
            "VALUES (?, ?, ?)",
            (DEFAULT_USER_ID, DEFAULT_CASH_BALANCE, now),
        )
        # Seed the ten default watchlist tickers (idempotent per UNIQUE).
        import uuid

        for ticker in DEFAULT_WATCHLIST:
            conn.execute(
                "INSERT OR IGNORE INTO watchlist (id, user_id, ticker, added_at) "
                "VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, ticker, now),
            )


def initialize(force: bool = False) -> Path:
    """Ensure the database exists, is schema-complete, and seeded.

    Safe to call repeatedly and from multiple threads. Returns the resolved path.
    """
    global _initialized_path

    path = get_db_path()
    path_str = str(path)

    if not force and _initialized_path == path_str:
        return path

    with _INIT_LOCK:
        # Re-check inside the lock (double-checked locking).
        if not force and _initialized_path == path_str:
            return path

        path.parent.mkdir(parents=True, exist_ok=True)
        conn = _connect(path)
        try:
            if force or not _tables_present(conn):
                _create_and_seed(conn)
        finally:
            conn.close()

        _initialized_path = path_str
        return path


def get_connection() -> sqlite3.Connection:
    """Return a ready-to-use connection, lazily initializing the DB first.

    Callers own the returned connection and must close it (the repository layer
    uses a context-managed helper for this).
    """
    path = initialize()
    return _connect(path)


def reset_init_cache() -> None:
    """Forget the initialized-path cache (test helper)."""
    global _initialized_path
    with _INIT_LOCK:
        _initialized_path = None
