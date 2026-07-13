"""Prompt builder: system + context + history + user turn assembly."""

from __future__ import annotations

import json

import pytest

from app import db
from app.llm.prompt import SYSTEM_PROMPT, build_messages, build_portfolio_context

pytestmark = pytest.mark.usefixtures("fresh_db", "wired_runtime")


def test_portfolio_context_has_live_data(cache):
    ctx = build_portfolio_context(price_cache=cache)
    payload = json.loads(ctx.split("\n", 1)[1])
    assert payload["cash_balance"] == db.DEFAULT_CASH_BALANCE
    tickers = {w["ticker"] for w in payload["watchlist"]}
    assert "AAPL" in tickers
    aapl = next(w for w in payload["watchlist"] if w["ticker"] == "AAPL")
    assert aapl["price"] == 190.0


def test_build_messages_order_and_history():
    db.insert_chat_message(role="user", content="earlier question")
    db.insert_chat_message(role="assistant", content="earlier answer")

    messages = build_messages("what next?")
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == SYSTEM_PROMPT
    assert messages[1]["role"] == "system"  # portfolio context
    # History in the middle, newest user turn last.
    assert messages[-1] == {"role": "user", "content": "what next?"}
    contents = [m["content"] for m in messages]
    assert "earlier question" in contents
    assert "earlier answer" in contents
    # History preserves chronological order.
    assert contents.index("earlier question") < contents.index("earlier answer")


def test_history_limit_respected():
    for i in range(30):
        db.insert_chat_message(role="user", content=f"msg{i}")
    messages = build_messages("now", history_limit=5)
    history = [m["content"] for m in messages if m["content"].startswith("msg")]
    assert history == ["msg25", "msg26", "msg27", "msg28", "msg29"]
