"""Chat route: ``POST /api/chat``.

Accepts ``{"message": str}``, runs the full LLM chat flow (context load, model
call, auto-execution of trades/watchlist changes, persistence), and returns the
complete JSON response — the conversational message plus the executed actions
(with per-action status and any validation errors surfaced to the user).

No token streaming: Cerebras inference is fast, so a single JSON response with a
frontend loading indicator is sufficient (PLAN.md §9).
"""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.llm import process_chat_message

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="The user's chat message")


class TradeActionOut(BaseModel):
    ticker: str
    side: str
    quantity: float
    status: str
    price: float | None = None
    cash_balance: float | None = None
    total_value: float | None = None
    error: str | None = None


class WatchlistActionOut(BaseModel):
    ticker: str
    action: str
    status: str
    error: str | None = None


class ChatActionsOut(BaseModel):
    trades: list[TradeActionOut] = Field(default_factory=list)
    watchlist_changes: list[WatchlistActionOut] = Field(default_factory=list)


class ChatResponseOut(BaseModel):
    message: str
    actions: ChatActionsOut


@router.post("", response_model=ChatResponseOut)
async def post_chat(req: ChatRequest) -> ChatResponseOut:
    """Send a message to FinAlly and get the complete response with executed actions."""
    payload = await process_chat_message(req.message)
    return ChatResponseOut(**payload)
