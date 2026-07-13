"""Full chat orchestration: trade auto-execution, validation errors, persistence."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from app import db
from app.llm import chat
from app.llm.schema import ChatResponse, TradeInstruction, WatchlistChange

pytestmark = pytest.mark.usefixtures("fresh_db", "wired_runtime")


async def test_mock_buy_executes_and_persists(mock_mode):
    start_cash = db.get_cash_balance()
    payload = await chat.process_chat_message("buy 10 AAPL")

    trades = payload["actions"]["trades"]
    assert trades[0]["status"] == "executed"
    assert trades[0]["ticker"] == "AAPL"
    # Cash debited by 10 * 190.
    assert db.get_cash_balance() == pytest.approx(start_cash - 1900.0)
    pos = db.get_position("AAPL")
    assert pos is not None and pos.quantity == 10

    # Both user + assistant messages persisted; assistant carries actions JSON.
    msgs = db.list_chat_messages()
    assert [m.role for m in msgs] == ["user", "assistant"]
    stored = json.loads(msgs[1].actions)
    assert stored["trades"][0]["status"] == "executed"


async def test_insufficient_cash_surfaces_error_not_raise():
    # Force a response that overdraws (100000 * 190 >> 10000 cash).
    resp = ChatResponse(
        message="Buying a lot",
        trades=[TradeInstruction(ticker="AAPL", side="buy", quantity=100000)],
    )
    with patch.object(chat, "generate_chat_response", return_value=resp):
        payload = await chat.process_chat_message("go big")

    trade = payload["actions"]["trades"][0]
    assert trade["status"] == "failed"
    assert "cash" in trade["error"].lower()
    # DB untouched: no position, cash unchanged.
    assert db.get_position("AAPL") is None
    assert db.get_cash_balance() == db.DEFAULT_CASH_BALANCE
    # Assistant message still persisted with the failed action recorded.
    stored = json.loads(db.list_chat_messages()[1].actions)
    assert stored["trades"][0]["status"] == "failed"


async def test_watchlist_add_via_chat(wired_runtime, mock_mode):
    payload = await chat.process_chat_message("add PYPL to watchlist")
    change = payload["actions"]["watchlist_changes"][0]
    assert change["status"] == "executed"
    assert "PYPL" in {i.ticker for i in db.list_watchlist()}
    assert "PYPL" in wired_runtime.added


async def test_watchlist_remove_via_chat(wired_runtime, mock_mode):
    payload = await chat.process_chat_message("remove AAPL from watchlist")
    change = payload["actions"]["watchlist_changes"][0]
    assert change["status"] == "executed"
    assert "AAPL" not in {i.ticker for i in db.list_watchlist()}


async def test_remove_absent_ticker_is_noop():
    resp = ChatResponse(
        message="removing",
        watchlist_changes=[WatchlistChange(ticker="ZZZZ", action="remove")],
    )
    with patch.object(chat, "generate_chat_response", return_value=resp):
        payload = await chat.process_chat_message("remove ZZZZ")
    change = payload["actions"]["watchlist_changes"][0]
    assert change["status"] == "noop"
    assert "error" in change


async def test_plain_message_persists_null_actions(mock_mode):
    payload = await chat.process_chat_message("how am I doing?")
    assert payload["actions"]["trades"] == []
    assert payload["actions"]["watchlist_changes"] == []
    # No actions -> assistant message actions column is NULL.
    assert db.list_chat_messages()[1].actions is None


async def test_sell_more_than_held_surfaces_error():
    resp = ChatResponse(
        message="selling",
        trades=[TradeInstruction(ticker="AAPL", side="sell", quantity=5)],
    )
    with patch.object(chat, "generate_chat_response", return_value=resp):
        payload = await chat.process_chat_message("sell 5 AAPL")
    trade = payload["actions"]["trades"][0]
    assert trade["status"] == "failed"
    assert "shares" in trade["error"].lower()


async def test_combined_trade_and_watchlist(wired_runtime, mock_mode):
    payload = await chat.process_chat_message("buy 3 MSFT and add PYPL to watchlist")
    assert payload["actions"]["trades"][0]["status"] == "executed"
    assert payload["actions"]["watchlist_changes"][0]["status"] == "executed"
    assert db.get_position("MSFT").quantity == 3
