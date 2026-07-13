"""LLM client: mock dispatch, real-call parsing, and graceful failure fallbacks."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from app.llm import client
from app.llm.schema import ChatResponse


def _fake_completion_returning(content: str) -> MagicMock:
    """Build a fake litellm completion() return value with the given content."""
    resp = MagicMock()
    resp.choices = [MagicMock()]
    resp.choices[0].message.content = content
    return resp


def test_mock_mode_bypasses_llm(monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    # If _call_llm were invoked it would explode; assert it is not.
    with patch.object(client, "_call_llm", side_effect=AssertionError("should not call")):
        r = client.generate_chat_response([], "buy 10 AAPL")
    assert r.trades[0].ticker == "AAPL"


def test_real_call_parses_structured_output(monkeypatch):
    monkeypatch.delenv("LLM_MOCK", raising=False)
    good = '{"message":"Done","trades":[{"ticker":"AAPL","side":"buy","quantity":4}]}'
    fake = _fake_completion_returning(good)
    with patch("litellm.completion", return_value=fake) as m:
        r = client.generate_chat_response([{"role": "user", "content": "x"}], "x")
    assert isinstance(r, ChatResponse)
    assert r.message == "Done"
    assert r.trades[0].quantity == 4
    # Called with structured-output params from the cerebras skill.
    _, kwargs = m.call_args
    assert kwargs["model"] == client.MODEL
    assert kwargs["response_format"] is ChatResponse
    assert kwargs["reasoning_effort"] == "low"
    assert kwargs["extra_body"] == client.EXTRA_BODY


def test_malformed_output_falls_back(monkeypatch):
    monkeypatch.delenv("LLM_MOCK", raising=False)
    fake = _fake_completion_returning("this is not json")
    with patch("litellm.completion", return_value=fake):
        r = client.generate_chat_response([{"role": "user", "content": "x"}], "x")
    assert isinstance(r, ChatResponse)
    assert r.trades == []
    assert r.watchlist_changes == []
    assert r.message  # a safe fallback message


def test_transport_error_falls_back(monkeypatch):
    monkeypatch.delenv("LLM_MOCK", raising=False)
    with patch("litellm.completion", side_effect=RuntimeError("network down")):
        r = client.generate_chat_response([{"role": "user", "content": "x"}], "x")
    assert isinstance(r, ChatResponse)
    assert r.message
    assert r.trades == []
