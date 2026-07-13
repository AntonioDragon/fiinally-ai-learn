"""Watchlist CRUD, uniqueness, and cash-balance operations."""

from __future__ import annotations

import pytest

from app import db
from app.db import InsufficientCashError


def test_add_new_ticker(fresh_db):
    item = db.add_watchlist_ticker("PYPL")
    assert item.ticker == "PYPL"
    tickers = {i.ticker for i in db.list_watchlist()}
    assert "PYPL" in tickers


def test_add_ticker_normalizes_case(fresh_db):
    item = db.add_watchlist_ticker("  pypl ")
    assert item.ticker == "PYPL"


def test_add_duplicate_is_idempotent(fresh_db):
    first = db.add_watchlist_ticker("PYPL")
    second = db.add_watchlist_ticker("pypl")
    assert first.id == second.id  # same row returned, no new insert
    tickers = [i.ticker for i in db.list_watchlist()]
    assert tickers.count("PYPL") == 1


def test_add_existing_seed_ticker_no_duplicate(fresh_db):
    db.add_watchlist_ticker("AAPL")
    tickers = [i.ticker for i in db.list_watchlist()]
    assert tickers.count("AAPL") == 1


def test_remove_ticker(fresh_db):
    assert db.remove_watchlist_ticker("AAPL") is True
    tickers = {i.ticker for i in db.list_watchlist()}
    assert "AAPL" not in tickers


def test_remove_missing_ticker_returns_false(fresh_db):
    assert db.remove_watchlist_ticker("NOPE") is False


def test_add_empty_ticker_raises(fresh_db):
    with pytest.raises(ValueError):
        db.add_watchlist_ticker("   ")


def test_uniqueness_constraint_enforced_at_db(fresh_db):
    # Bypass the idempotent helper and hit the raw UNIQUE constraint directly.
    import sqlite3

    conn = db.get_connection()
    try:
        with pytest.raises(sqlite3.IntegrityError):
            with conn:
                conn.execute(
                    "INSERT INTO watchlist (id, user_id, ticker, added_at) "
                    "VALUES (?, ?, ?, ?)",
                    ("x1", "default", "AAPL", "2026-01-01T00:00:00+00:00"),
                )
    finally:
        conn.close()


def test_get_and_set_cash_balance(fresh_db):
    assert db.get_cash_balance() == 10000.0
    db.set_cash_balance(5000.0)
    assert db.get_cash_balance() == 5000.0


def test_adjust_cash_balance(fresh_db):
    new = db.adjust_cash_balance(-2500.0)
    assert new == 7500.0
    assert db.get_cash_balance() == 7500.0


def test_adjust_cash_overdraw_raises(fresh_db):
    with pytest.raises(InsufficientCashError):
        db.adjust_cash_balance(-20000.0)
    # Balance untouched after failed adjust.
    assert db.get_cash_balance() == 10000.0


def test_get_cash_missing_user_raises(fresh_db):
    with pytest.raises(KeyError):
        db.get_cash_balance(user_id="ghost")
