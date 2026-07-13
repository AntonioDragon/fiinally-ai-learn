"""Fixtures for database-layer tests.

Each test gets a fresh, isolated SQLite file via a temp ``FINALLY_DB_PATH`` and a
reset init-cache so lazy initialization runs cleanly per test.
"""

from __future__ import annotations

import pytest

from app import db


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    """Point the DB at a throwaway file and reset the init cache.

    Yields the resolved DB path. The database is NOT pre-initialized, so tests
    can assert on lazy-init behavior; call ``db.initialize()`` or any accessor to
    trigger it.
    """
    db_path = tmp_path / "test_finally.db"
    monkeypatch.setenv("FINALLY_DB_PATH", str(db_path))
    db.reset_init_cache()
    yield db_path
    db.reset_init_cache()
