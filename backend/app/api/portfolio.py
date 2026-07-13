"""Portfolio routes: view, trade, history."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app import db
from app.services import TradeValidationError, execute_trade, get_portfolio_view

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


# --------------------------------------------------------------------------- #
# Response / request models
# --------------------------------------------------------------------------- #
class PositionOut(BaseModel):
    ticker: str
    quantity: float
    avg_cost: float
    current_price: float | None
    market_value: float | None
    cost_basis: float
    unrealized_pnl: float | None
    unrealized_pnl_percent: float | None


class PortfolioOut(BaseModel):
    cash_balance: float
    positions: list[PositionOut]
    holdings_value: float
    total_value: float
    total_cost_basis: float
    total_unrealized_pnl: float
    total_unrealized_pnl_percent: float


class TradeRequest(BaseModel):
    ticker: str = Field(..., min_length=1, description="Ticker symbol, e.g. AAPL")
    quantity: float = Field(..., gt=0, description="Number of shares (fractional allowed)")
    side: str = Field(..., description="'buy' or 'sell'")


class TradeOut(BaseModel):
    id: str
    ticker: str
    side: str
    quantity: float
    price: float
    executed_at: str


class PositionSummaryOut(BaseModel):
    ticker: str
    quantity: float
    avg_cost: float


class TradeResponse(BaseModel):
    trade: TradeOut
    position: PositionSummaryOut | None
    cash_balance: float
    total_value: float


class SnapshotOut(BaseModel):
    total_value: float
    recorded_at: str


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #
@router.get("", response_model=PortfolioOut)
async def get_portfolio() -> PortfolioOut:
    """Current positions, cash, total value and unrealized P&L (live prices)."""
    view = get_portfolio_view()
    return PortfolioOut(**view.to_dict())


@router.post("/trade", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
async def post_trade(req: TradeRequest) -> TradeResponse:
    """Execute a market order at the current cache price.

    Validation failures (insufficient cash/shares, unknown price, bad side)
    return 400 with a clear message — never 500.
    """
    try:
        result = execute_trade(req.ticker, req.quantity, req.side)
    except TradeValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from None

    trade = result.trade
    position = result.position
    return TradeResponse(
        trade=TradeOut(
            id=trade.id,
            ticker=trade.ticker,
            side=trade.side,
            quantity=trade.quantity,
            price=trade.price,
            executed_at=trade.executed_at,
        ),
        position=(
            PositionSummaryOut(
                ticker=position.ticker,
                quantity=position.quantity,
                avg_cost=position.avg_cost,
            )
            if position
            else None
        ),
        cash_balance=round(result.cash_balance, 2),
        total_value=round(result.total_value, 2),
    )


@router.get("/history", response_model=list[SnapshotOut])
async def get_history() -> list[SnapshotOut]:
    """Portfolio value snapshots over time (oldest-first, for the P&L chart)."""
    snapshots = db.list_portfolio_snapshots()
    return [
        SnapshotOut(total_value=s.total_value, recorded_at=s.recorded_at) for s in snapshots
    ]
