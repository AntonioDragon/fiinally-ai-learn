"""FinAlly LLM integration: prompt construction, the model call, structured-output
parsing, deterministic mock mode, and the chat orchestration flow (PLAN.md §9).

Public API::

    from app.llm import process_chat_message, ChatResponse

``process_chat_message`` is the single entry point used by ``POST /api/chat``.
"""

from .chat import process_chat_message
from .client import generate_chat_response
from .mock import mock_completion
from .prompt import build_messages, build_portfolio_context
from .schema import ChatResponse, TradeInstruction, WatchlistChange

__all__ = [
    "process_chat_message",
    "generate_chat_response",
    "mock_completion",
    "build_messages",
    "build_portfolio_context",
    "ChatResponse",
    "TradeInstruction",
    "WatchlistChange",
]
