"""Typed data models for the database layer.

These frozen dataclasses are the return types of the data-access API. They keep
callers (Backend API, LLM engineers) decoupled from raw ``sqlite3.Row`` objects.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UserProfile:
    """A user's account state (single row per user)."""

    id: str
    cash_balance: float
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "cash_balance": self.cash_balance,
            "created_at": self.created_at,
        }


@dataclass(frozen=True, slots=True)
class WatchlistItem:
    """A ticker the user is watching."""

    id: str
    user_id: str
    ticker: str
    added_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "ticker": self.ticker,
            "added_at": self.added_at,
        }


@dataclass(frozen=True, slots=True)
class Position:
    """A current holding (one row per ticker per user)."""

    id: str
    user_id: str
    ticker: str
    quantity: float
    avg_cost: float
    updated_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "ticker": self.ticker,
            "quantity": self.quantity,
            "avg_cost": self.avg_cost,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True, slots=True)
class Trade:
    """A single executed trade (append-only log entry)."""

    id: str
    user_id: str
    ticker: str
    side: str  # "buy" or "sell"
    quantity: float
    price: float
    executed_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "ticker": self.ticker,
            "side": self.side,
            "quantity": self.quantity,
            "price": self.price,
            "executed_at": self.executed_at,
        }


@dataclass(frozen=True, slots=True)
class PortfolioSnapshot:
    """A recorded total portfolio value at a point in time."""

    id: str
    user_id: str
    total_value: float
    recorded_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "total_value": self.total_value,
            "recorded_at": self.recorded_at,
        }


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """A single conversation message with the LLM assistant."""

    id: str
    user_id: str
    role: str  # "user" or "assistant"
    content: str
    actions: str | None  # JSON string; null for user messages
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "role": self.role,
            "content": self.content,
            "actions": self.actions,
            "created_at": self.created_at,
        }
