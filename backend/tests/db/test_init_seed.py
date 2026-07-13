"""Fresh-DB initialization and seed-data correctness."""

from __future__ import annotations

import sqlite3

from app import db
from app.db.schema import DEFAULT_WATCHLIST, REQUIRED_TABLES


def test_lazy_init_creates_file(fresh_db):
    assert not fresh_db.exists()
    db.initialize()
    assert fresh_db.exists()


def test_first_access_triggers_init(fresh_db):
    # No explicit initialize(); the accessor must lazily create + seed.
    assert not fresh_db.exists()
    balance = db.get_cash_balance()
    assert fresh_db.exists()
    assert balance == 10000.0


def test_all_required_tables_created(fresh_db):
    db.initialize()
    conn = sqlite3.connect(str(fresh_db))
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    finally:
        conn.close()
    names = {r[0] for r in rows}
    for table in REQUIRED_TABLES:
        assert table in names


def test_default_user_seeded(fresh_db):
    profile = db.get_user_profile()
    assert profile is not None
    assert profile.id == "default"
    assert profile.cash_balance == 10000.0
    assert profile.created_at  # ISO string present


def test_default_watchlist_seeded(fresh_db):
    items = db.list_watchlist()
    tickers = {i.ticker for i in items}
    assert tickers == set(DEFAULT_WATCHLIST)
    assert len(items) == 10


def test_watchlist_items_have_uuid_and_user(fresh_db):
    items = db.list_watchlist()
    for item in items:
        assert item.user_id == "default"
        assert len(item.id) == 36  # UUID4 string
        assert "-" in item.id


def test_reinit_is_idempotent(fresh_db):
    db.initialize()
    db.add_watchlist_ticker("PYPL")
    # Force re-init cache clear then initialize again; must NOT wipe or double-seed.
    db.reset_init_cache()
    db.initialize()
    items = db.list_watchlist()
    tickers = [i.ticker for i in items]
    assert tickers.count("AAPL") == 1  # no duplicate seeds
    assert "PYPL" in tickers  # user data preserved


def test_wal_and_foreign_keys_enabled(fresh_db):
    conn = db.get_connection()
    try:
        journal = conn.execute("PRAGMA journal_mode").fetchone()[0]
        fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    finally:
        conn.close()
    assert journal.lower() == "wal"
    assert fk == 1


def test_db_path_env_override(fresh_db):
    # fresh_db fixture set FINALLY_DB_PATH; get_db_path must reflect it.
    assert db.get_db_path() == fresh_db
