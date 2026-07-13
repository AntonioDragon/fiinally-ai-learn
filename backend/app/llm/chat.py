"""Chat orchestration — the full flow behind ``POST /api/chat`` (PLAN.md §9).

``process_chat_message`` ties everything together:

  1. Persist the user message to ``chat_messages``.
  2. Build the prompt (system + portfolio context + recent history + user turn).
  3. Call the LLM (or the deterministic mock) for a structured ``ChatResponse``.
  4. Auto-execute the requested trades and watchlist changes — no confirmation.
     Trades go through the shared ``execute_trade`` path (identical validation to
     manual trades); ``TradeValidationError`` is caught and surfaced back to the
     user in the actions payload so the assistant can inform them.
  5. Persist the assistant message with an ``actions`` JSON blob.
  6. Return the complete response payload for the frontend.

The returned dict shape::

    {
      "message": str,
      "actions": {
        "trades": [ {ticker, side, quantity, status, ... , error?} ],
        "watchlist_changes": [ {ticker, action, status, error?} ]
      }
    }
"""

from __future__ import annotations

import json
import logging

from app import db
from app.services import (
    TradeValidationError,
    add_watchlist_entry,
    execute_trade,
    remove_watchlist_entry,
)

from .client import generate_chat_response
from .prompt import build_messages
from .schema import ChatResponse

logger = logging.getLogger(__name__)


async def _execute_trades(response: ChatResponse) -> list[dict]:
    """Execute each requested trade via the shared path; collect per-trade results."""
    results: list[dict] = []
    for instr in response.trades:
        record = {
            "ticker": instr.ticker,
            "side": instr.side,
            "quantity": instr.quantity,
        }
        try:
            result = execute_trade(instr.ticker, instr.quantity, instr.side)
            record["status"] = "executed"
            record["price"] = result.trade.price
            record["cash_balance"] = round(result.cash_balance, 2)
            record["total_value"] = round(result.total_value, 2)
        except TradeValidationError as exc:
            record["status"] = "failed"
            record["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - surface unexpected errors, don't 500
            logger.exception("Unexpected error executing LLM trade %s", record)
            record["status"] = "failed"
            record["error"] = f"Unexpected error: {exc}"
        results.append(record)
    return results


async def _apply_watchlist_changes(response: ChatResponse) -> list[dict]:
    """Apply each watchlist change; collect per-change results."""
    results: list[dict] = []
    for change in response.watchlist_changes:
        record = {"ticker": change.ticker, "action": change.action}
        try:
            if change.action == "add":
                await add_watchlist_entry(change.ticker)
                record["status"] = "executed"
            else:  # "remove"
                removed = await remove_watchlist_entry(change.ticker)
                record["status"] = "executed" if removed else "noop"
                if not removed:
                    record["error"] = f"'{change.ticker}' was not on the watchlist."
        except ValueError as exc:
            record["status"] = "failed"
            record["error"] = str(exc)
        except Exception as exc:  # noqa: BLE001 - surface unexpected errors, don't 500
            logger.exception("Unexpected error applying watchlist change %s", record)
            record["status"] = "failed"
            record["error"] = f"Unexpected error: {exc}"
        results.append(record)
    return results


async def process_chat_message(
    user_message: str,
    user_id: str = db.DEFAULT_USER_ID,
) -> dict:
    """Run the full chat flow and return the complete response payload."""
    # 1. Persist the user turn first so it is part of the durable history.
    db.insert_chat_message(role="user", content=user_message, user_id=user_id)

    # 2-3. Build the prompt and get a structured response (mock or real).
    messages = build_messages(user_message, user_id=user_id)
    response = generate_chat_response(messages, user_message)

    # 4. Auto-execute actions through the shared service paths.
    trade_results = await _execute_trades(response)
    watchlist_results = await _apply_watchlist_changes(response)

    actions = {
        "trades": trade_results,
        "watchlist_changes": watchlist_results,
    }

    # 5. Persist the assistant turn with the actions blob (null-ish if no actions).
    has_actions = bool(trade_results or watchlist_results)
    actions_json = json.dumps(actions) if has_actions else None
    db.insert_chat_message(
        role="assistant",
        content=response.message,
        actions=actions_json,
        user_id=user_id,
    )

    # 6. Complete payload for the frontend.
    return {"message": response.message, "actions": actions}
