"""Trade execution service — the single source of truth for trades.

``execute_trade`` is the ONE code path used by both manual trades
(``POST /api/portfolio/trade``) and LLM-driven trades. It:

  1. Resolves the current market price from the shared ``PriceCache``.
  2. Records the trade atomically via ``db.record_trade`` (cash + position +
     trade log commit or roll back together).
  3. Writes a ``portfolio_snapshot`` immediately after (PLAN.md §7).

Validation failures (unknown price, insufficient cash, insufficient shares,
non-positive quantity, invalid side) surface as ``TradeValidationError`` so
callers can return a clean 4xx. Nothing in the DB changes on a failed trade.
"""

from __future__ import annotations

from dataclasses import dataclass

from app import db
from app.db import InsufficientCashError, InsufficientSharesError
from app.market import PriceCache

from . import portfolio, runtime
from .errors import TradeValidationError

_VALID_SIDES = ("buy", "sell")


@dataclass(frozen=True)
class TradeResult:
    """Outcome of a successful trade execution."""

    trade: db.Trade
    position: db.Position | None  # None when a sell fully closed the position
    cash_balance: float
    total_value: float  # portfolio total value snapshotted right after the fill

    def to_dict(self) -> dict:
        return {
            "trade": self.trade.to_dict(),
            "position": self.position.to_dict() if self.position else None,
            "cash_balance": round(self.cash_balance, 2),
            "total_value": round(self.total_value, 2),
        }


def execute_trade(
    ticker: str,
    quantity: float,
    side: str,
    price_cache: PriceCache | None = None,
    user_id: str = db.DEFAULT_USER_ID,
) -> TradeResult:
    """Execute a market order at the current cache price. Single shared path.

    Parameters
    ----------
    ticker: symbol to trade (case-insensitive; normalized to upper).
    quantity: number of shares (> 0; fractional allowed).
    side: ``"buy"`` or ``"sell"`` (case-insensitive).
    price_cache: defaults to the shared runtime cache; pass explicitly in tests.
    user_id: single-user default.

    Returns a ``TradeResult``. Raises ``TradeValidationError`` for any
    user-correctable problem; the DB is left untouched on failure.
    """
    cache = price_cache or runtime.get_price_cache()

    # --- Normalize & validate inputs up front (clear messages) ---
    if ticker is None or not str(ticker).strip():
        raise TradeValidationError("Ticker is required.")
    normalized = str(ticker).strip().upper()

    side_normalized = str(side).strip().lower() if side is not None else ""
    if side_normalized not in _VALID_SIDES:
        raise TradeValidationError(f"Invalid side '{side}'. Must be 'buy' or 'sell'.")

    if quantity is None or quantity <= 0:
        raise TradeValidationError("Quantity must be greater than zero.")

    # --- Resolve current market price ---
    price = cache.get_price(normalized)
    if price is None:
        raise TradeValidationError(
            f"No market price available for '{normalized}'. "
            "Add it to the watchlist and wait for a quote before trading."
        )
    if price <= 0:
        raise TradeValidationError(f"Invalid market price for '{normalized}'.")

    # --- Atomic trade (cash + position + log) ---
    try:
        trade, position, cash_balance = db.record_trade(
            normalized, side_normalized, quantity, price, user_id=user_id
        )
    except InsufficientCashError:
        needed = round(quantity * price, 2)
        raise TradeValidationError(
            f"Insufficient cash to buy {quantity} {normalized} at ${price:.2f} "
            f"(need ${needed:.2f})."
        ) from None
    except InsufficientSharesError:
        held = db.get_position(normalized, user_id=user_id)
        held_qty = held.quantity if held else 0
        raise TradeValidationError(
            f"Insufficient shares to sell {quantity} {normalized} (hold {held_qty})."
        ) from None
    except ValueError as exc:
        # e.g. non-positive quantity/price slipping through the DB primitive.
        raise TradeValidationError(str(exc)) from None

    # --- Snapshot immediately after the fill (PLAN.md §7) ---
    positions = db.list_positions(user_id=user_id)
    total_value = portfolio.compute_portfolio_value(cash_balance, positions, cache)
    db.insert_portfolio_snapshot(total_value, user_id=user_id)

    return TradeResult(
        trade=trade,
        position=position,
        cash_balance=cash_balance,
        total_value=total_value,
    )
