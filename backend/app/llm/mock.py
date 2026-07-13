"""Deterministic mock LLM for tests, CI, and dev without an API key.

Activated when the env var ``LLM_MOCK=true``. Instead of calling OpenRouter,
:func:`mock_completion` inspects the user's message with simple, deterministic
regex rules and returns a :class:`~app.llm.schema.ChatResponse`. This lets the
Integration Tester drive a buy, a sell, and a watchlist add/remove through the
chat endpoint reproducibly.

Mock behavior (case-insensitive, first matching rule wins per category):

Trades — a message containing a buy/sell verb, a quantity, and a ticker yields a
trade instruction. Recognized patterns (examples):
  - "buy 10 AAPL"            -> buy 10 AAPL
  - "sell 5 shares of TSLA"  -> sell 5 TSLA
  - "purchase 2 nvda"        -> buy 2 NVDA
  Verbs: buy/purchase/acquire -> "buy"; sell/dump/offload -> "sell".
  The quantity is the first integer/decimal in the message; the ticker is the
  first 1-5 uppercase-letter token (when typed uppercase) or the token following
  the quantity.

Watchlist — "add <TICKER> to (the )?watchlist" / "watch <TICKER>" -> add;
  "remove <TICKER> from (the )?watchlist" / "unwatch <TICKER>" -> remove.

If nothing matches, a friendly deterministic message with empty arrays is
returned. Multiple actions in one message are supported (e.g. a trade + a
watchlist change), which is handy for E2E coverage.
"""

from __future__ import annotations

import re

from .schema import ChatResponse, TradeInstruction, WatchlistChange

_QTY = r"(\d+(?:\.\d+)?)"
_TICKER = r"([A-Za-z]{1,5})"

# "buy 10 AAPL", "purchase 2 shares of nvda", "sell 5 TSLA"
_TRADE_RE = re.compile(
    rf"\b(?P<verb>buy|purchase|acquire|sell|dump|offload)\b"
    rf"\s+{_QTY}\s+(?:shares?\s+of\s+)?{_TICKER}\b",
    re.IGNORECASE,
)

# "add PYPL to watchlist", "watch PYPL"
_WATCH_ADD_RE = re.compile(
    rf"\b(?:add\s+{_TICKER}\s+to(?:\s+the)?\s+watchlist|watch\s+{_TICKER})\b",
    re.IGNORECASE,
)

# "remove AAPL from watchlist", "unwatch AAPL"
_WATCH_REMOVE_RE = re.compile(
    rf"\b(?:remove\s+{_TICKER}\s+from(?:\s+the)?\s+watchlist|unwatch\s+{_TICKER})\b",
    re.IGNORECASE,
)

_BUY_VERBS = {"buy", "purchase", "acquire"}


def _parse_trades(text: str) -> list[TradeInstruction]:
    trades: list[TradeInstruction] = []
    for m in _TRADE_RE.finditer(text):
        verb = m.group("verb").lower()
        side = "buy" if verb in _BUY_VERBS else "sell"
        quantity = float(m.group(2))
        ticker = m.group(3).upper()
        trades.append(TradeInstruction(ticker=ticker, side=side, quantity=quantity))
    return trades


def _parse_watchlist(text: str) -> list[WatchlistChange]:
    changes: list[WatchlistChange] = []
    for m in _WATCH_ADD_RE.finditer(text):
        ticker = (m.group(1) or m.group(2)).upper()
        changes.append(WatchlistChange(ticker=ticker, action="add"))
    for m in _WATCH_REMOVE_RE.finditer(text):
        ticker = (m.group(1) or m.group(2)).upper()
        changes.append(WatchlistChange(ticker=ticker, action="remove"))
    return changes


def mock_completion(user_message: str) -> ChatResponse:
    """Return a deterministic ``ChatResponse`` for the given user message."""
    text = user_message or ""
    trades = _parse_trades(text)
    watchlist_changes = _parse_watchlist(text)

    parts: list[str] = []
    for t in trades:
        parts.append(f"{t.side.capitalize()}ing {t.quantity:g} share(s) of {t.ticker}.")
    for c in watchlist_changes:
        verb = "Adding" if c.action == "add" else "Removing"
        prep = "to" if c.action == "add" else "from"
        parts.append(f"{verb} {c.ticker} {prep} your watchlist.")

    if parts:
        message = "[FinAlly mock] " + " ".join(parts)
    else:
        message = (
            "[FinAlly mock] I'm running in mock mode. Try commands like "
            "'buy 10 AAPL', 'sell 5 TSLA', or 'add PYPL to watchlist'."
        )

    return ChatResponse(
        message=message,
        trades=trades,
        watchlist_changes=watchlist_changes,
    )
