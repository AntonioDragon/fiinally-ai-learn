# LLM_READY — AI Chat Endpoint (Phase 2, LLM half)

Status: **READY**. The `/api/chat` endpoint, structured-output schema, prompt
builder, real + mock LLM client, and full orchestration flow are complete,
tested (42 new LLM tests; 202 total green), and lint-clean. LLM trades reuse the
shared `execute_trade` path — identical validation to manual trades.

## Endpoint

### `POST /api/chat`
Request: `{"message": str}` (non-empty; `422` on empty/missing).

Response `200`:
```json
{
  "message": "conversational reply",
  "actions": {
    "trades": [
      {"ticker":"AAPL","side":"buy","quantity":10,"status":"executed",
       "price":190.0,"cash_balance":8100.0,"total_value":10000.0}
    ],
    "watchlist_changes": [
      {"ticker":"PYPL","action":"add","status":"executed"}
    ]
  }
}
```
- Trade `status`: `"executed"` or `"failed"` (with an `error` string, e.g.
  insufficient cash/shares). Failed trades leave the DB untouched — the error is
  surfaced so the user is informed; the endpoint never 500s on a bad trade.
- Watchlist `status`: `"executed"`, `"noop"` (remove of an absent ticker, with
  `error`), or `"failed"`.
- Both the user and assistant messages are persisted to `chat_messages`; the
  assistant row carries the `actions` JSON (NULL when no actions were taken).

## Mock mode (for the Integration Tester) — set `LLM_MOCK=true`

Deterministic, no network. `mock_completion` parses the user message with simple
regex (case-insensitive) so E2E can drive real trades/watchlist changes:

| Say this | Effect |
|---|---|
| `buy 10 AAPL` | buy 10 AAPL |
| `sell 5 shares of TSLA` | sell 5 TSLA |
| `purchase 2 nvda` | buy 2 NVDA (lowercase ticker ok) |
| `add PYPL to watchlist` / `watch PYPL` | watchlist add PYPL |
| `remove AAPL from watchlist` / `unwatch AAPL` | watchlist remove AAPL |
| `buy 3 MSFT and add PYPL to watchlist` | both actions in one turn |
| anything else | message-only reply, empty action arrays |

Trade verbs: `buy`/`purchase`/`acquire` → buy; `sell`/`dump`/`offload` → sell.
Pattern: `<verb> <qty> [shares of] <TICKER>`. Mock replies are prefixed
`[FinAlly mock]`. Same input always yields the same output.

Note: the mock only proposes the action — it still flows through `execute_trade`,
so a `buy 100000 AAPL` in mock mode returns `status:"failed"` (insufficient cash),
exercising the real validation path. Seed tickers priced in the cache (AAPL 190,
GOOGL 175, MSFT 420, TSLA 250, NVDA 120 in tests) execute cleanly.

## Files

- `backend/app/llm/schema.py` — `ChatResponse`, `TradeInstruction`, `WatchlistChange`.
- `backend/app/llm/prompt.py` — system prompt + portfolio/watchlist context + history.
- `backend/app/llm/client.py` — LiteLLM/OpenRouter (Cerebras) call + mock dispatch + safe fallback.
- `backend/app/llm/mock.py` — deterministic intent parser.
- `backend/app/llm/chat.py` — `process_chat_message` orchestration.
- `backend/app/api/chat.py` — the FastAPI router (wired into `app/main.py`).
- `backend/tests/llm/` — 42 tests.

## Dependency note

`litellm` is pinned `<1.92.0` in `pyproject.toml`: 1.92+ dropped the pure-Python
wheel and requires a Rust toolchain to build, which fails in the container/CI.
1.91.3 ships `py3-none-any` wheels. Do not bump past 1.92 without adding Rust to
the build image.

## Verification

```bash
cd backend && uv run --extra dev pytest tests/llm -v     # 42 passed
cd backend && uv run --extra dev pytest -q               # 202 passed
cd backend && uv run --extra dev ruff check app tests/llm # clean
cd backend && uv run python -c "import app.main"          # ok
```
