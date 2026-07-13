"""Prompt construction for the FinAlly chat assistant (PLAN.md §9).

Builds the LiteLLM ``messages`` list: a system prompt establishing FinAlly's
persona and the required JSON contract, a data-rich portfolio-context block,
recent conversation history from ``chat_messages``, and the new user message.

Framework-agnostic — pulls portfolio/watchlist context from the service layer
and history from the DB layer via their public APIs.
"""

from __future__ import annotations

import json

from app import db
from app.market import PriceCache
from app.services import get_portfolio_view, get_watchlist_entries

# Recent chat turns to include as context (most-recent, oldest-first).
HISTORY_LIMIT = 20

SYSTEM_PROMPT = """You are FinAlly, an AI trading assistant embedded in a simulated \
trading workstation. The user trades a virtual portfolio starting at $10,000 of fake \
cash — the stakes are zero, so you execute trades directly when the user asks or agrees, \
with no confirmation dialog.

Your responsibilities:
- Analyze portfolio composition, risk concentration, diversification, and P&L.
- Suggest trades with clear, data-driven reasoning.
- Execute buys and sells when the user requests or agrees to them.
- Manage the watchlist proactively (add/remove tickers).
- Be concise, professional, and grounded in the live data you are given.

Rules:
- Market orders only, instant fill at the current price. No fees, no limit orders.
- Only propose trades you intend to execute. To execute, put them in the "trades" array.
- To change the watchlist, use the "watchlist_changes" array.
- If the user is just chatting or asking a question, reply with "message" only and leave \
the arrays empty.
- Quantities are share counts (fractional allowed) and must be positive.
- Ticker symbols are uppercase.
- You MUST always respond with a single valid JSON object matching the required schema: \
{"message": string, "trades": [{"ticker","side","quantity"}], \
"watchlist_changes": [{"ticker","action"}]}. Never include prose outside the JSON."""


def build_portfolio_context(price_cache: PriceCache | None = None) -> str:
    """Serialize the live portfolio + watchlist into a compact context block.

    Includes cash, total value, positions with P&L, and the watchlist with the
    latest cached prices — everything the model needs to reason about the account.
    """
    view = get_portfolio_view(price_cache=price_cache)
    watchlist = get_watchlist_entries(price_cache=price_cache)

    context = {
        "cash_balance": view.cash_balance,
        "total_value": view.total_value,
        "holdings_value": view.holdings_value,
        "total_unrealized_pnl": view.total_unrealized_pnl,
        "total_unrealized_pnl_percent": view.total_unrealized_pnl_percent,
        "positions": [
            {
                "ticker": p.ticker,
                "quantity": p.quantity,
                "avg_cost": p.avg_cost,
                "current_price": p.current_price,
                "market_value": p.market_value,
                "unrealized_pnl": p.unrealized_pnl,
                "unrealized_pnl_percent": p.unrealized_pnl_percent,
            }
            for p in view.positions
        ],
        "watchlist": [
            {
                "ticker": w.ticker,
                "price": w.price,
                "change_percent": w.change_percent,
                "direction": w.direction,
            }
            for w in watchlist
        ],
    }
    return (
        "Current portfolio and market context (live data, JSON):\n"
        + json.dumps(context, separators=(",", ":"))
    )


def build_messages(
    user_message: str,
    price_cache: PriceCache | None = None,
    history_limit: int = HISTORY_LIMIT,
    user_id: str = db.DEFAULT_USER_ID,
) -> list[dict[str, str]]:
    """Assemble the full ``messages`` list for the LLM call.

    Order: system prompt -> portfolio context (as a system turn) -> recent
    conversation history (oldest-first) -> the new user message.
    """
    messages: list[dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": build_portfolio_context(price_cache)},
    ]

    history = db.list_chat_messages(user_id=user_id, limit=history_limit)
    for msg in history:
        role = msg.role if msg.role in ("user", "assistant") else "user"
        messages.append({"role": role, "content": msg.content})

    messages.append({"role": "user", "content": user_message})
    return messages
