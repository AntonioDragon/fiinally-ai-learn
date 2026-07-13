"""Structured-output schema for the FinAlly chat assistant (PLAN.md §9).

The LLM is asked to emit JSON matching :class:`ChatResponse`. Trades and
watchlist changes are optional; ``message`` is always required. These Pydantic
models are used both as the LiteLLM ``response_format`` (Structured Outputs) and
to validate/parse the model's raw JSON.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TradeSide = Literal["buy", "sell"]
WatchlistAction = Literal["add", "remove"]


class TradeInstruction(BaseModel):
    """A single trade the assistant wants to auto-execute."""

    ticker: str = Field(..., description="Ticker symbol, e.g. AAPL")
    side: TradeSide = Field(..., description="'buy' or 'sell'")
    quantity: float = Field(..., gt=0, description="Number of shares (fractional allowed)")


class WatchlistChange(BaseModel):
    """A single watchlist modification the assistant wants to apply."""

    ticker: str = Field(..., description="Ticker symbol, e.g. PYPL")
    action: WatchlistAction = Field(..., description="'add' or 'remove'")


class ChatResponse(BaseModel):
    """The complete structured response the LLM must return.

    ``trades`` / ``watchlist_changes`` default to empty lists so a plain
    conversational reply (message only) is valid.
    """

    message: str = Field(..., description="Conversational response shown to the user")
    trades: list[TradeInstruction] = Field(
        default_factory=list, description="Trades to auto-execute (optional)"
    )
    watchlist_changes: list[WatchlistChange] = Field(
        default_factory=list, description="Watchlist modifications (optional)"
    )
