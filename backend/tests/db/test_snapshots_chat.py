"""Portfolio snapshots and chat message persistence."""

from __future__ import annotations

import json

import pytest

from app import db

# --------------------------------------------------------------------------- #
# Portfolio snapshots
# --------------------------------------------------------------------------- #


def test_insert_and_list_snapshots(fresh_db):
    db.insert_portfolio_snapshot(10000.0)
    db.insert_portfolio_snapshot(10500.0)
    snaps = db.list_portfolio_snapshots()
    assert len(snaps) == 2
    # oldest-first chart order
    assert snaps[0].total_value == 10000.0
    assert snaps[1].total_value == 10500.0


def test_snapshot_limit_returns_recent_chronological(fresh_db):
    for v in (100.0, 200.0, 300.0, 400.0):
        db.insert_portfolio_snapshot(v)
    recent = db.list_portfolio_snapshots(limit=2)
    assert [s.total_value for s in recent] == [300.0, 400.0]


def test_snapshots_empty_initially(fresh_db):
    assert db.list_portfolio_snapshots() == []


# --------------------------------------------------------------------------- #
# Chat messages
# --------------------------------------------------------------------------- #


def test_insert_user_message_null_actions(fresh_db):
    msg = db.insert_chat_message("user", "hello")
    assert msg.role == "user"
    assert msg.actions is None


def test_insert_assistant_message_with_actions(fresh_db):
    actions = json.dumps({"trades": [{"ticker": "AAPL", "side": "buy", "quantity": 1}]})
    msg = db.insert_chat_message("assistant", "Bought 1 AAPL", actions=actions)
    assert msg.role == "assistant"
    assert json.loads(msg.actions)["trades"][0]["ticker"] == "AAPL"


def test_list_chat_messages_chronological(fresh_db):
    db.insert_chat_message("user", "first")
    db.insert_chat_message("assistant", "second")
    db.insert_chat_message("user", "third")
    msgs = db.list_chat_messages()
    assert [m.content for m in msgs] == ["first", "second", "third"]


def test_chat_limit_returns_recent_chronological(fresh_db):
    for i in range(5):
        db.insert_chat_message("user", f"m{i}")
    recent = db.list_chat_messages(limit=2)
    assert [m.content for m in recent] == ["m3", "m4"]


def test_invalid_role_raises(fresh_db):
    with pytest.raises(ValueError):
        db.insert_chat_message("system", "nope")


def test_chat_empty_initially(fresh_db):
    assert db.list_chat_messages() == []
