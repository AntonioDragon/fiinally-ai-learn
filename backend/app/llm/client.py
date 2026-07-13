"""LLM client: call the model via LiteLLM/OpenRouter (Cerebras) or the mock.

Uses the cerebras skill's recipe: ``completion()`` with model
``openrouter/openai/gpt-oss-120b``, ``reasoning_effort="low"``, the Cerebras
provider ``extra_body``, and Structured Outputs via ``response_format``.

``generate_chat_response`` is the single entry point:
  - If ``LLM_MOCK=true`` (env), delegate to the deterministic mock — no network.
  - Otherwise call the real model and parse the structured JSON into a
    :class:`ChatResponse`.

Any failure (network error, malformed JSON, schema mismatch) is caught and a
safe fallback ``ChatResponse`` is returned so the endpoint never 500s.
"""

from __future__ import annotations

import logging
import os

from pydantic import ValidationError

from .mock import mock_completion
from .schema import ChatResponse

logger = logging.getLogger(__name__)

MODEL = "openrouter/openai/gpt-oss-120b"
EXTRA_BODY = {"provider": {"order": ["cerebras"]}}

_FALLBACK_MESSAGE = (
    "Sorry, I couldn't process that request just now. Please try again."
)


def _mock_enabled() -> bool:
    return os.environ.get("LLM_MOCK", "").strip().lower() == "true"


def _fallback(message: str = _FALLBACK_MESSAGE) -> ChatResponse:
    """A safe, action-free response used when the model call/parse fails."""
    return ChatResponse(message=message, trades=[], watchlist_changes=[])


def _call_llm(messages: list[dict[str, str]]) -> ChatResponse:
    """Call the real model via LiteLLM and parse the structured output.

    Imported lazily so tests and mock-mode runs don't require litellm to be
    importable/configured. Raised exceptions are handled by the caller.
    """
    from litellm import completion  # local import: heavy, optional at runtime

    response = completion(
        model=MODEL,
        messages=messages,
        response_format=ChatResponse,
        reasoning_effort="low",
        extra_body=EXTRA_BODY,
    )
    content = response.choices[0].message.content
    return ChatResponse.model_validate_json(content)


def generate_chat_response(
    messages: list[dict[str, str]],
    user_message: str,
) -> ChatResponse:
    """Return a parsed ``ChatResponse`` for the assembled prompt.

    ``messages`` is the full LiteLLM prompt (system + context + history + user).
    ``user_message`` is the raw latest user text, used by the deterministic mock.
    Never raises: on any error a safe fallback response is returned.
    """
    if _mock_enabled():
        return mock_completion(user_message)

    try:
        return _call_llm(messages)
    except ValidationError:
        logger.exception("LLM returned malformed/invalid structured output")
        return _fallback()
    except Exception:  # noqa: BLE001 - never surface an LLM/transport error as a 500
        logger.exception("LLM call failed")
        return _fallback()
