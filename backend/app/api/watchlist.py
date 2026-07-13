"""Watchlist routes: list, add, remove."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services import (
    add_watchlist_entry,
    get_watchlist_entries,
    remove_watchlist_entry,
)

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class WatchlistEntryOut(BaseModel):
    ticker: str
    price: float | None
    previous_price: float | None
    change: float | None
    change_percent: float | None
    direction: str | None
    added_at: str


class AddTickerRequest(BaseModel):
    ticker: str = Field(..., min_length=1, description="Ticker symbol to add, e.g. PYPL")


@router.get("", response_model=list[WatchlistEntryOut])
async def get_watchlist() -> list[WatchlistEntryOut]:
    """Current watchlist tickers with their latest cached prices."""
    entries = get_watchlist_entries()
    return [WatchlistEntryOut(**e.to_dict()) for e in entries]


@router.post("", response_model=WatchlistEntryOut, status_code=status.HTTP_201_CREATED)
async def add_ticker(req: AddTickerRequest) -> WatchlistEntryOut:
    """Add a ticker to the watchlist and start streaming its price. Idempotent."""
    try:
        entry = await add_watchlist_entry(req.ticker)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from None
    return WatchlistEntryOut(**entry.to_dict())


@router.delete("/{ticker}", status_code=status.HTTP_200_OK)
async def delete_ticker(ticker: str) -> dict:
    """Remove a ticker from the watchlist and stop streaming it.

    Returns ``{"removed": bool}``. 404 if the ticker was not on the watchlist.
    """
    try:
        removed = await remove_watchlist_entry(ticker)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from None
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"'{ticker.strip().upper()}' is not on the watchlist.",
        )
    return {"removed": True, "ticker": ticker.strip().upper()}
