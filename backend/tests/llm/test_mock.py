"""Mock-mode determinism and intent parsing (drives the Integration Tester's E2E)."""

from __future__ import annotations

import pytest

from app.llm.mock import mock_completion


def test_buy_intent():
    r = mock_completion("Please buy 10 AAPL")
    assert len(r.trades) == 1
    assert r.trades[0].ticker == "AAPL"
    assert r.trades[0].side == "buy"
    assert r.trades[0].quantity == 10


def test_sell_shares_of_phrasing():
    r = mock_completion("sell 5 shares of TSLA now")
    assert r.trades == [
        type(r.trades[0])(ticker="TSLA", side="sell", quantity=5),
    ]


def test_purchase_verb_lowercase_ticker():
    r = mock_completion("purchase 2 nvda")
    assert r.trades[0].ticker == "NVDA"
    assert r.trades[0].side == "buy"
    assert r.trades[0].quantity == 2


def test_watchlist_add():
    r = mock_completion("add PYPL to the watchlist")
    assert r.watchlist_changes[0].ticker == "PYPL"
    assert r.watchlist_changes[0].action == "add"


def test_watch_shorthand():
    r = mock_completion("watch SHOP")
    assert r.watchlist_changes[0].ticker == "SHOP"
    assert r.watchlist_changes[0].action == "add"


def test_watchlist_remove():
    r = mock_completion("remove AAPL from watchlist")
    assert r.watchlist_changes[0].ticker == "AAPL"
    assert r.watchlist_changes[0].action == "remove"


def test_unwatch_shorthand():
    r = mock_completion("unwatch META")
    assert r.watchlist_changes[0].action == "remove"


def test_combined_trade_and_watchlist():
    r = mock_completion("buy 3 MSFT and add PYPL to watchlist")
    assert len(r.trades) == 1
    assert r.trades[0].ticker == "MSFT"
    assert len(r.watchlist_changes) == 1
    assert r.watchlist_changes[0].ticker == "PYPL"


def test_no_intent_returns_message_only():
    r = mock_completion("how is my portfolio doing?")
    assert r.trades == []
    assert r.watchlist_changes == []
    assert r.message


@pytest.mark.parametrize("msg", ["buy 10 AAPL", "sell 5 TSLA", "add PYPL to watchlist", "hi"])
def test_deterministic_repeatable(msg):
    a = mock_completion(msg)
    b = mock_completion(msg)
    assert a.model_dump() == b.model_dump()
