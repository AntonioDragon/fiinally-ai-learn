# DB_READY — Database Layer Public API (Phase 1)

Status: **READY**. Schema, lazy init/seed, and the typed data-access API are complete, tested (46 tests green), and lint-clean.

Backend API and LLM engineers: import everything from `app.db`. Do not touch `app/db/` internals or write SQL yourselves — call these functions.

```python
from app import db
```

## Where things live

| File | Purpose |
|---|---|
| `backend/app/db/__init__.py` | Public API re-exports (import from here) |
| `backend/app/db/schema.py` | DDL + seed constants |
| `backend/app/db/connection.py` | Path config, lazy init, connection factory |
| `backend/app/db/repository.py` | All data-access functions |
| `backend/app/db/models.py` | Typed frozen dataclasses (return types) |

## Configuration & lifecycle

- **DB path**: env var `FINALLY_DB_PATH`, default `<project-root>/db/finally.db` (maps to `/app/db/finally.db` in the container volume). Read at call time.
- **Lazy init**: the first data-access call creates the schema and seeds defaults if missing. You may also call `db.initialize()` explicitly at app startup (idempotent, thread-safe).
- **Concurrency**: connection-per-operation, WAL journal mode, `foreign_keys=ON`, 30s busy timeout. A module-level lock guards one-time init. Safe to call from async request handlers and background tasks. Each call opens and closes its own short-lived connection — no shared global connection to manage.
- **Timestamps**: ISO-8601 UTC strings (seconds precision), e.g. `2026-07-13T01:29:00+00:00`.
- **`user_id`**: every function accepts an optional `user_id: str = "default"`. Ignore it for now (single-user).

## Return types (frozen dataclasses, all have `.to_dict()`)

- `UserProfile(id, cash_balance, created_at)`
- `WatchlistItem(id, user_id, ticker, added_at)`
- `Position(id, user_id, ticker, quantity, avg_cost, updated_at)`
- `Trade(id, user_id, ticker, side, quantity, price, executed_at)`
- `PortfolioSnapshot(id, user_id, total_value, recorded_at)`
- `ChatMessage(id, user_id, role, content, actions, created_at)`  — `actions` is a JSON string or `None`

## Exceptions

- `InsufficientCashError` — a buy (or `adjust_cash_balance`) would overdraw cash.
- `InsufficientSharesError` — a sell exceeds held quantity.
- `ValueError` — invalid side/role, non-positive quantity/price, empty ticker.
- `KeyError` — referenced user profile does not exist.

## Lifecycle

```python
initialize(force: bool = False) -> pathlib.Path      # ensure schema+seed; idempotent
get_db_path() -> pathlib.Path                         # resolved DB file path
get_connection() -> sqlite3.Connection                # tuned conn (init first); caller closes
utcnow_iso() -> str                                   # ISO-8601 UTC timestamp helper
reset_init_cache() -> None                            # test helper only
```

## User profile / cash

```python
get_user_profile(user_id="default") -> UserProfile | None
get_cash_balance(user_id="default") -> float                     # raises KeyError if user missing
set_cash_balance(new_balance: float, user_id="default") -> float # absolute set; returns new balance
adjust_cash_balance(delta: float, user_id="default") -> float    # atomic += delta; InsufficientCashError if <0
```

## Watchlist

```python
list_watchlist(user_id="default") -> list[WatchlistItem]                 # ordered by added_at, ticker
add_watchlist_ticker(ticker: str, user_id="default") -> WatchlistItem    # idempotent, uppercases ticker; returns existing row if present
remove_watchlist_ticker(ticker: str, user_id="default") -> bool          # True if a row was deleted
```

## Positions

```python
list_positions(user_id="default") -> list[Position]                      # ordered by ticker
get_position(ticker: str, user_id="default") -> Position | None
upsert_position(ticker, quantity, avg_cost, user_id="default") -> Position   # low-level; sets absolute values
delete_position(ticker: str, user_id="default") -> bool                  # True if deleted
```

`upsert_position` is a primitive — for actual trading use `record_trade` (below), which keeps cash + position + trade log consistent.

## Trades

```python
insert_trade(ticker, side, quantity, price, user_id="default") -> Trade   # log only, NO cash/position side effects
list_trades(user_id="default", limit: int | None = None) -> list[Trade]   # newest-first
record_trade(ticker, side, quantity, price, user_id="default")
        -> tuple[Trade, Position | None, float]
```

**`record_trade` is the atomic trade primitive** — use it for both manual trades and LLM-executed trades:

- `side` is `"buy"` or `"sell"` (case-insensitive); `quantity` and `price` must be > 0. Fractional quantities supported.
- **Buy**: validates cash (`InsufficientCashError` if short), debits `quantity * price`, increases the position, recomputes weighted-average cost.
- **Sell**: validates shares (`InsufficientSharesError` if short), credits cash, decreases the position (deletes the row when it hits zero — `avg_cost` unchanged on sells).
- Returns `(trade, position_or_None, new_cash_balance)`. `position` is `None` when a sell fully closed the position.
- All three effects (trade log, position, cash) commit together or roll back together. On any validation failure **nothing changes**.

> Note: `record_trade` does not take/return a market price on its own — the caller (Backend service) passes the current market price from the price cache. Snapshotting after a trade (PLAN.md §7) is the service's responsibility via `insert_portfolio_snapshot`.

## Portfolio snapshots

```python
insert_portfolio_snapshot(total_value: float, user_id="default") -> PortfolioSnapshot
list_portfolio_snapshots(user_id="default", limit: int | None = None) -> list[PortfolioSnapshot]
```

Returned **oldest-first** (chart order). With `limit`, returns the most recent `limit` snapshots, still oldest-first.

## Chat messages

```python
insert_chat_message(role: str, content: str, actions: str | None = None, user_id="default") -> ChatMessage
list_chat_messages(user_id="default", limit: int | None = None) -> list[ChatMessage]
```

- `role` is `"user"` or `"assistant"` (case-insensitive; `ValueError` otherwise).
- `actions` is a JSON **string** (serialize it yourself with `json.dumps`) or `None` for user messages.
- `list_chat_messages` returns **oldest-first** (conversation order). With `limit`, returns the most recent `limit` messages, still oldest-first — convenient for building the LLM context window.

## Seed constants (importable)

```python
db.DEFAULT_USER_ID        # "default"
db.DEFAULT_CASH_BALANCE   # 10000.0
db.DEFAULT_WATCHLIST      # ("AAPL","GOOGL","MSFT","AMZN","TSLA","NVDA","META","JPM","V","NFLX")
```

## Tests / verification

```bash
cd backend && uv run --extra dev pytest tests/db -v      # 46 passed
cd backend && uv run --extra dev ruff check app/db tests/db   # clean
```
