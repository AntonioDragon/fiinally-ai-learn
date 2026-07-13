"""Tests for the trading service — the single shared execute_trade path."""

from __future__ import annotations

import pytest

from app import db
from app.services import TradeValidationError, execute_trade
from app.services.trading import execute_trade as raw_execute


def test_buy_debits_cash_and_opens_position(fresh_db, cache):
    result = execute_trade("AAPL", 10, "buy", price_cache=cache)

    assert result.trade.side == "buy"
    assert result.trade.quantity == 10
    assert result.trade.price == 190.0
    # 10000 - 10*190 = 8100
    assert result.cash_balance == pytest.approx(8100.0)
    assert result.position is not None
    assert result.position.quantity == 10
    assert result.position.avg_cost == pytest.approx(190.0)
    # A snapshot was written immediately after the fill.
    snaps = db.list_portfolio_snapshots()
    assert len(snaps) == 1
    assert snaps[-1].total_value == pytest.approx(10000.0)  # cash 8100 + 10*190


def test_buy_case_insensitive_ticker_and_side(fresh_db, cache):
    result = execute_trade("aapl", 1, "BUY", price_cache=cache)
    assert result.trade.ticker == "AAPL"
    assert result.trade.side == "buy"


def test_fractional_shares_supported(fresh_db, cache):
    result = execute_trade("MSFT", 0.5, "buy", price_cache=cache)
    assert result.position.quantity == pytest.approx(0.5)
    assert result.cash_balance == pytest.approx(10000.0 - 0.5 * 420.0)


def test_average_cost_math_on_multiple_buys(fresh_db, cache):
    execute_trade("AAPL", 10, "buy", price_cache=cache)  # @190
    cache.update("AAPL", 210.0)
    result = execute_trade("AAPL", 10, "buy", price_cache=cache)  # @210
    # weighted avg = (10*190 + 10*210) / 20 = 200
    assert result.position.quantity == pytest.approx(20)
    assert result.position.avg_cost == pytest.approx(200.0)


def test_sell_credits_cash_and_reduces_position(fresh_db, cache):
    execute_trade("AAPL", 10, "buy", price_cache=cache)
    cache.update("AAPL", 200.0)
    result = execute_trade("AAPL", 4, "sell", price_cache=cache)
    assert result.position is not None
    assert result.position.quantity == pytest.approx(6)
    # cash: 10000 - 1900 (buy) + 4*200 (sell) = 8900
    assert result.cash_balance == pytest.approx(8900.0)


def test_sell_entire_position_closes_it(fresh_db, cache):
    execute_trade("AAPL", 5, "buy", price_cache=cache)
    result = execute_trade("AAPL", 5, "sell", price_cache=cache)
    assert result.position is None
    assert db.get_position("AAPL") is None


def test_insufficient_cash_raises_and_no_side_effects(fresh_db, cache):
    # 100 * 420 = 42000 > 10000
    with pytest.raises(TradeValidationError) as exc:
        execute_trade("MSFT", 100, "buy", price_cache=cache)
    assert "Insufficient cash" in str(exc.value)
    assert db.get_cash_balance() == pytest.approx(10000.0)
    assert db.get_position("MSFT") is None
    assert db.list_trades() == []
    assert db.list_portfolio_snapshots() == []


def test_oversell_raises_and_no_side_effects(fresh_db, cache):
    execute_trade("AAPL", 5, "buy", price_cache=cache)
    cash_before = db.get_cash_balance()
    with pytest.raises(TradeValidationError) as exc:
        execute_trade("AAPL", 10, "sell", price_cache=cache)
    assert "Insufficient shares" in str(exc.value)
    assert db.get_position("AAPL").quantity == pytest.approx(5)
    assert db.get_cash_balance() == pytest.approx(cash_before)


def test_unknown_ticker_no_price_raises(fresh_db, cache):
    with pytest.raises(TradeValidationError) as exc:
        execute_trade("ZZZZ", 1, "buy", price_cache=cache)
    assert "No market price" in str(exc.value)


def test_invalid_side_raises(fresh_db, cache):
    with pytest.raises(TradeValidationError):
        execute_trade("AAPL", 1, "hold", price_cache=cache)


def test_non_positive_quantity_raises(fresh_db, cache):
    with pytest.raises(TradeValidationError):
        execute_trade("AAPL", 0, "buy", price_cache=cache)
    with pytest.raises(TradeValidationError):
        execute_trade("AAPL", -3, "buy", price_cache=cache)


def test_empty_ticker_raises(fresh_db, cache):
    with pytest.raises(TradeValidationError):
        execute_trade("   ", 1, "buy", price_cache=cache)


def test_execute_uses_runtime_cache_when_not_passed(fresh_db, wired_runtime):
    # No price_cache arg -> falls back to runtime.get_price_cache()
    result = raw_execute("GOOGL", 2, "buy")
    assert result.trade.ticker == "GOOGL"
    assert result.cash_balance == pytest.approx(10000.0 - 2 * 175.0)
