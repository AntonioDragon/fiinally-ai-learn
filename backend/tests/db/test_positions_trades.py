"""Positions, trade log, and atomic trade execution."""

from __future__ import annotations

import pytest

from app import db
from app.db import InsufficientCashError, InsufficientSharesError

# --------------------------------------------------------------------------- #
# Position primitives
# --------------------------------------------------------------------------- #


def test_upsert_and_get_position(fresh_db):
    pos = db.upsert_position("AAPL", 10, 190.0)
    assert pos.ticker == "AAPL"
    fetched = db.get_position("AAPL")
    assert fetched is not None
    assert fetched.quantity == 10
    assert fetched.avg_cost == 190.0


def test_upsert_updates_existing(fresh_db):
    db.upsert_position("AAPL", 10, 190.0)
    updated = db.upsert_position("AAPL", 20, 195.0)
    assert updated.quantity == 20
    all_aapl = [p for p in db.list_positions() if p.ticker == "AAPL"]
    assert len(all_aapl) == 1  # unique per (user, ticker)


def test_get_missing_position_returns_none(fresh_db):
    assert db.get_position("AAPL") is None


def test_delete_position(fresh_db):
    db.upsert_position("AAPL", 10, 190.0)
    assert db.delete_position("AAPL") is True
    assert db.get_position("AAPL") is None
    assert db.delete_position("AAPL") is False


# --------------------------------------------------------------------------- #
# Trade log primitive
# --------------------------------------------------------------------------- #


def test_insert_and_list_trades(fresh_db):
    db.insert_trade("AAPL", "buy", 5, 190.0)
    db.insert_trade("AAPL", "sell", 2, 200.0)
    trades = db.list_trades()
    assert len(trades) == 2
    # newest-first ordering
    assert trades[0].side == "sell"


def test_list_trades_limit(fresh_db):
    for i in range(5):
        db.insert_trade("AAPL", "buy", 1, 100.0 + i)
    assert len(db.list_trades(limit=3)) == 3


# --------------------------------------------------------------------------- #
# Atomic record_trade
# --------------------------------------------------------------------------- #


def test_record_buy_updates_cash_position_and_log(fresh_db):
    trade, pos, cash = db.record_trade("AAPL", "buy", 10, 190.0)
    assert trade.side == "buy"
    assert pos is not None
    assert pos.quantity == 10
    assert pos.avg_cost == 190.0
    assert cash == 10000.0 - 1900.0
    assert db.get_cash_balance() == 8100.0
    assert len(db.list_trades()) == 1


def test_record_buy_weighted_average_cost(fresh_db):
    db.record_trade("AAPL", "buy", 10, 100.0)  # 1000
    _, pos, _ = db.record_trade("AAPL", "buy", 10, 200.0)  # 2000
    assert pos is not None
    assert pos.quantity == 20
    assert pos.avg_cost == pytest.approx(150.0)  # (1000+2000)/20


def test_record_sell_reduces_position_and_credits_cash(fresh_db):
    db.record_trade("AAPL", "buy", 10, 100.0)  # cash 9000, qty 10
    trade, pos, cash = db.record_trade("AAPL", "sell", 4, 120.0)
    assert trade.side == "sell"
    assert pos is not None
    assert pos.quantity == 6
    assert pos.avg_cost == 100.0  # unchanged on sell
    assert cash == pytest.approx(9000.0 + 480.0)


def test_record_sell_full_closes_position(fresh_db):
    db.record_trade("AAPL", "buy", 10, 100.0)
    trade, pos, cash = db.record_trade("AAPL", "sell", 10, 130.0)
    assert pos is None  # position fully closed
    assert db.get_position("AAPL") is None
    assert cash == pytest.approx(9000.0 + 1300.0)


def test_buy_insufficient_cash_is_atomic(fresh_db):
    with pytest.raises(InsufficientCashError):
        db.record_trade("AAPL", "buy", 1000, 190.0)  # 190,000 > 10,000
    # Nothing changed: no position, no trade, full cash.
    assert db.get_cash_balance() == 10000.0
    assert db.get_position("AAPL") is None
    assert db.list_trades() == []


def test_sell_insufficient_shares_is_atomic(fresh_db):
    db.record_trade("AAPL", "buy", 5, 100.0)  # cash 9500
    with pytest.raises(InsufficientSharesError):
        db.record_trade("AAPL", "sell", 10, 120.0)
    # State unchanged from after the buy.
    assert db.get_cash_balance() == 9500.0
    pos = db.get_position("AAPL")
    assert pos is not None and pos.quantity == 5
    assert len(db.list_trades()) == 1  # only the buy logged


def test_record_trade_invalid_side(fresh_db):
    with pytest.raises(ValueError):
        db.record_trade("AAPL", "hold", 1, 100.0)


def test_record_trade_non_positive_quantity(fresh_db):
    with pytest.raises(ValueError):
        db.record_trade("AAPL", "buy", 0, 100.0)


def test_record_trade_non_positive_price(fresh_db):
    with pytest.raises(ValueError):
        db.record_trade("AAPL", "buy", 1, 0)


def test_fractional_shares_supported(fresh_db):
    _, pos, cash = db.record_trade("AAPL", "buy", 0.5, 100.0)
    assert pos is not None
    assert pos.quantity == pytest.approx(0.5)
    assert cash == pytest.approx(9950.0)
