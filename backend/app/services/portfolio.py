"""Portfolio valuation service.

Computes the live portfolio view: each position priced at the current market
price from the shared ``PriceCache``, unrealized P&L, percentage change, and the
total account value (cash + market value of holdings).

Framework-agnostic. Both the REST ``GET /api/portfolio`` route and the LLM chat
endpoint use ``get_portfolio_view`` to build identical context.
"""

from __future__ import annotations

from dataclasses import dataclass

from app import db
from app.market import PriceCache

from . import runtime


@dataclass(frozen=True)
class PositionView:
    """A single holding valued at the current market price.

    ``current_price`` / market-derived fields are ``None`` when the price cache
    has no quote for the ticker yet (e.g. just after startup, before the first
    market-data tick).
    """

    ticker: str
    quantity: float
    avg_cost: float
    current_price: float | None
    market_value: float | None
    cost_basis: float
    unrealized_pnl: float | None
    unrealized_pnl_percent: float | None

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "quantity": self.quantity,
            "avg_cost": self.avg_cost,
            "current_price": self.current_price,
            "market_value": self.market_value,
            "cost_basis": self.cost_basis,
            "unrealized_pnl": self.unrealized_pnl,
            "unrealized_pnl_percent": self.unrealized_pnl_percent,
        }


@dataclass(frozen=True)
class PortfolioView:
    """The full portfolio snapshot: cash, positions, and totals."""

    cash_balance: float
    positions: list[PositionView]
    holdings_value: float
    total_value: float
    total_cost_basis: float
    total_unrealized_pnl: float
    total_unrealized_pnl_percent: float

    def to_dict(self) -> dict:
        return {
            "cash_balance": self.cash_balance,
            "positions": [p.to_dict() for p in self.positions],
            "holdings_value": self.holdings_value,
            "total_value": self.total_value,
            "total_cost_basis": self.total_cost_basis,
            "total_unrealized_pnl": self.total_unrealized_pnl,
            "total_unrealized_pnl_percent": self.total_unrealized_pnl_percent,
        }


def _build_position_view(position: db.Position, price: float | None) -> PositionView:
    cost_basis = round(position.quantity * position.avg_cost, 2)
    if price is None:
        return PositionView(
            ticker=position.ticker,
            quantity=position.quantity,
            avg_cost=position.avg_cost,
            current_price=None,
            market_value=None,
            cost_basis=cost_basis,
            unrealized_pnl=None,
            unrealized_pnl_percent=None,
        )

    market_value = round(position.quantity * price, 2)
    unrealized_pnl = round(market_value - cost_basis, 2)
    pnl_percent = round((unrealized_pnl / cost_basis) * 100, 4) if cost_basis else 0.0
    return PositionView(
        ticker=position.ticker,
        quantity=position.quantity,
        avg_cost=position.avg_cost,
        current_price=price,
        market_value=market_value,
        cost_basis=cost_basis,
        unrealized_pnl=unrealized_pnl,
        unrealized_pnl_percent=pnl_percent,
    )


def compute_portfolio_value(
    cash_balance: float,
    positions: list[db.Position],
    price_cache: PriceCache,
) -> float:
    """Total account value = cash + market value of holdings.

    Positions with no current price fall back to their cost basis (avg_cost),
    so the total is always well-defined even before the first market tick.
    """
    holdings = 0.0
    for pos in positions:
        price = price_cache.get_price(pos.ticker)
        holdings += pos.quantity * (price if price is not None else pos.avg_cost)
    return round(cash_balance + holdings, 2)


def get_portfolio_view(
    price_cache: PriceCache | None = None,
    user_id: str = db.DEFAULT_USER_ID,
) -> PortfolioView:
    """Build the full live portfolio view for a user.

    ``price_cache`` defaults to the shared runtime cache; pass one explicitly in
    unit tests. Positions with no quote fall back to cost basis for the totals
    but expose ``None`` market fields on their individual view.
    """
    cache = price_cache or runtime.get_price_cache()
    cash_balance = db.get_cash_balance(user_id=user_id)
    positions = db.list_positions(user_id=user_id)

    views: list[PositionView] = []
    holdings_value = 0.0
    total_cost_basis = 0.0
    for pos in positions:
        price = cache.get_price(pos.ticker)
        view = _build_position_view(pos, price)
        views.append(view)
        total_cost_basis += view.cost_basis
        # Fall back to cost basis when no live price is available.
        holdings_value += view.market_value if view.market_value is not None else view.cost_basis

    holdings_value = round(holdings_value, 2)
    total_cost_basis = round(total_cost_basis, 2)
    total_value = round(cash_balance + holdings_value, 2)
    total_unrealized_pnl = round(holdings_value - total_cost_basis, 2)
    total_pnl_percent = (
        round((total_unrealized_pnl / total_cost_basis) * 100, 4) if total_cost_basis else 0.0
    )

    return PortfolioView(
        cash_balance=round(cash_balance, 2),
        positions=views,
        holdings_value=holdings_value,
        total_value=total_value,
        total_cost_basis=total_cost_basis,
        total_unrealized_pnl=total_unrealized_pnl,
        total_unrealized_pnl_percent=total_pnl_percent,
    )
