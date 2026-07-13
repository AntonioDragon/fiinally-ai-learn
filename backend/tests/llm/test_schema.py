"""Structured-output parsing: all valid schema shapes + graceful malformed handling."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.llm.schema import ChatResponse, TradeInstruction, WatchlistChange


def test_message_only_is_valid():
    r = ChatResponse.model_validate_json('{"message": "hello"}')
    assert r.message == "hello"
    assert r.trades == []
    assert r.watchlist_changes == []


def test_full_schema_parses():
    raw = (
        '{"message": "Buying now", '
        '"trades": [{"ticker": "AAPL", "side": "buy", "quantity": 10}], '
        '"watchlist_changes": [{"ticker": "PYPL", "action": "add"}]}'
    )
    r = ChatResponse.model_validate_json(raw)
    assert r.message == "Buying now"
    assert r.trades == [TradeInstruction(ticker="AAPL", side="buy", quantity=10)]
    assert r.watchlist_changes == [WatchlistChange(ticker="PYPL", action="add")]


def test_multiple_trades_and_changes():
    raw = (
        '{"message": "ok", '
        '"trades": [{"ticker":"AAPL","side":"buy","quantity":1.5},'
        '{"ticker":"TSLA","side":"sell","quantity":2}], '
        '"watchlist_changes": [{"ticker":"NVDA","action":"add"},'
        '{"ticker":"META","action":"remove"}]}'
    )
    r = ChatResponse.model_validate_json(raw)
    assert len(r.trades) == 2
    assert r.trades[0].quantity == 1.5
    assert len(r.watchlist_changes) == 2
    assert r.watchlist_changes[1].action == "remove"


def test_fractional_quantity_allowed():
    r = ChatResponse.model_validate_json(
        '{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":0.25}]}'
    )
    assert r.trades[0].quantity == 0.25


def test_missing_message_is_invalid():
    with pytest.raises(ValidationError):
        ChatResponse.model_validate_json('{"trades": []}')


def test_invalid_side_rejected():
    with pytest.raises(ValidationError):
        ChatResponse.model_validate_json(
            '{"message":"x","trades":[{"ticker":"AAPL","side":"hold","quantity":1}]}'
        )


def test_invalid_watchlist_action_rejected():
    with pytest.raises(ValidationError):
        ChatResponse.model_validate_json(
            '{"message":"x","watchlist_changes":[{"ticker":"AAPL","action":"star"}]}'
        )


def test_non_positive_quantity_rejected():
    with pytest.raises(ValidationError):
        ChatResponse.model_validate_json(
            '{"message":"x","trades":[{"ticker":"AAPL","side":"buy","quantity":0}]}'
        )


def test_malformed_json_raises():
    with pytest.raises(ValidationError):
        ChatResponse.model_validate_json("not json at all")
