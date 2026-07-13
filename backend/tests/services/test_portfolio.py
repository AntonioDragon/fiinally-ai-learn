"""Tests for the portfolio valuation service."""

from __future__ import annotations

import pytest

from app import db
from app.services import execute_trade, get_portfolio_view
from app.services.portfolio import compute_portfolio_value


def test_empty_portfolio_is_all_cash(fresh_db, cache):
    view = get_portfolio_view(price_cache=cache)
    assert view.cash_balance == pytest.approx(10000.0)
    assert view.positions == []
    assert view.holdings_value == pytest.approx(0.0)
    assert view.total_value == pytest.approx(10000.0)
    assert view.total_unrealized_pnl == pytest.approx(0.0)


def test_unrealized_pnl_positive(fresh_db, cache):
    execute_trade("AAPL", 10, "buy", price_cache=cache)  # cost 1900 @190
    cache.update("AAPL", 200.0)  # price up
    view = get_portfolio_view(price_cache=cache)
    pos = view.positions[0]
    assert pos.ticker == "AAPL"
    assert pos.current_price == pytest.approx(200.0)
    assert pos.market_value == pytest.approx(2000.0)
    assert pos.cost_basis == pytest.approx(1900.0)
    assert pos.unrealized_pnl == pytest.approx(100.0)
    assert pos.unrealized_pnl_percent == pytest.approx(5.2632, abs=1e-3)
    # total: cash 8100 + 2000 = 10100
    assert view.total_value == pytest.approx(10100.0)
    assert view.total_unrealized_pnl == pytest.approx(100.0)


def test_unrealized_pnl_negative(fresh_db, cache):
    execute_trade("MSFT", 2, "buy", price_cache=cache)  # cost 840 @420
    cache.update("MSFT", 400.0)
    view = get_portfolio_view(price_cache=cache)
    pos = view.positions[0]
    assert pos.unrealized_pnl == pytest.approx(-40.0)  # (400-420)*2
    assert view.total_unrealized_pnl == pytest.approx(-40.0)


def test_position_without_price_falls_back_to_cost_basis(fresh_db, cache):
    execute_trade("AAPL", 10, "buy", price_cache=cache)
    # Remove the price so the position has no live quote.
    cache.remove("AAPL")
    view = get_portfolio_view(price_cache=cache)
    pos = view.positions[0]
    assert pos.current_price is None
    assert pos.market_value is None
    assert pos.unrealized_pnl is None
    # Total falls back to cost basis (cash 8100 + 1900 cost = 10000).
    assert view.total_value == pytest.approx(10000.0)


def test_compute_portfolio_value_helper(fresh_db, cache):
    execute_trade("AAPL", 10, "buy", price_cache=cache)
    positions = db.list_positions()
    cash = db.get_cash_balance()
    total = compute_portfolio_value(cash, positions, cache)
    assert total == pytest.approx(10000.0)
