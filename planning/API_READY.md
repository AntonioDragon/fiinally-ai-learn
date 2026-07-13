# API_READY — Backend REST Surface (Phase 2)

Status: **READY**. REST routes, shared services, app entry point, and tests are
complete (41 new tests; 160 total green) and lint-clean.

All endpoints are same-origin under `/api/*` (no CORS). Errors return JSON
`{"detail": "<message>"}` with an appropriate 4xx status — never 500 for
user-correctable problems. Pydantic request-schema violations (missing field,
`quantity <= 0`, empty `ticker`) return `422` with FastAPI's standard validation
body.

Base URL in the container: `http://localhost:8000`.

---

## Health

### `GET /api/health`
Liveness probe (Docker).
```json
200 → {"status": "ok"}
```

---

## Market data (already implemented — for reference)

### `GET /api/stream/prices`  (SSE, `text/event-stream`)
Connect with `EventSource`. Every ~500ms (on change) the server pushes one event
whose `data` is a JSON object keyed by ticker:
```json
data: {"AAPL": {"ticker":"AAPL","price":190.50,"previous_price":190.20,"timestamp":1752...,"change":0.30,"change_percent":0.1578,"direction":"up"}, ...}
```
`direction` ∈ `"up" | "down" | "flat"`. The stream includes a `retry: 1000`
directive so the browser auto-reconnects.

---

## Portfolio

### `GET /api/portfolio`
Live portfolio: cash, positions valued at the current cache price, unrealized
P&L, and totals. Positions with no quote yet have `null` market fields and fall
back to cost basis in the totals.
```json
200 → {
  "cash_balance": 8100.0,
  "positions": [
    {
      "ticker": "AAPL",
      "quantity": 10.0,
      "avg_cost": 190.0,
      "current_price": 200.0,     // null if no quote yet
      "market_value": 2000.0,     // null if no quote yet
      "cost_basis": 1900.0,
      "unrealized_pnl": 100.0,    // null if no quote yet
      "unrealized_pnl_percent": 5.2632  // null if no quote yet
    }
  ],
  "holdings_value": 2000.0,
  "total_value": 10100.0,           // cash + holdings
  "total_cost_basis": 1900.0,
  "total_unrealized_pnl": 100.0,
  "total_unrealized_pnl_percent": 5.2632
}
```

### `POST /api/portfolio/trade`
Execute a market order at the current cache price (instant fill, no fees).
Request:
```json
{"ticker": "AAPL", "quantity": 10, "side": "buy"}   // side: "buy" | "sell"; quantity > 0, fractional OK
```
Success:
```json
201 → {
  "trade": {"id":"<uuid>","ticker":"AAPL","side":"buy","quantity":10.0,"price":190.0,"executed_at":"2026-07-13T..."},
  "position": {"ticker":"AAPL","quantity":10.0,"avg_cost":190.0},  // null if a sell fully closed the position
  "cash_balance": 8100.0,
  "total_value": 10000.0    // snapshot recorded immediately after the fill
}
```
Errors (all `400` with `{"detail": ...}`):
- Insufficient cash for a buy → `"Insufficient cash to buy ..."`
- Insufficient shares for a sell → `"Insufficient shares to sell ..."`
- No cache price for the ticker → `"No market price available for '...'. ..."`
- Invalid side (not buy/sell) → `"Invalid side '...'. Must be 'buy' or 'sell'."`

`422` when the request body fails schema validation (missing field,
`quantity <= 0`, empty `ticker`).

On any failure **nothing changes** in the DB (atomic).

### `GET /api/portfolio/history`
Portfolio value snapshots, **oldest-first** (P&L chart). Snapshots are written
every 30s by a background task and immediately after every trade.
```json
200 → [{"total_value": 10000.0, "recorded_at": "2026-07-13T..."}, ...]
```

---

## Watchlist

### `GET /api/watchlist`
Watchlist tickers enriched with the latest cached quote. `price` and the other
market fields are `null` until the first tick for that ticker.
```json
200 → [
  {"ticker":"AAPL","price":190.5,"previous_price":190.2,"change":0.3,"change_percent":0.1578,"direction":"up","added_at":"2026-07-13T..."},
  {"ticker":"GOOGL","price":null,"previous_price":null,"change":null,"change_percent":null,"direction":null,"added_at":"2026-07-13T..."}
]
```

### `POST /api/watchlist`
Add a ticker (idempotent; uppercased). Also starts the live stream for it.
```json
{"ticker": "PYPL"}
201 → {"ticker":"PYPL","price":null, ... ,"added_at":"..."}   // same shape as a GET entry
```
`422` if `ticker` is empty.

### `DELETE /api/watchlist/{ticker}`
Remove a ticker (case-insensitive). Also stops the live stream and clears the
cache entry.
```json
200 → {"removed": true, "ticker": "AAPL"}
404 → {"detail": "'ZZZZ' is not on the watchlist."}
```

---

## Chat (owned by the LLM Engineer — not implemented here)

### `POST /api/chat`
See PLAN.md §9. The LLM endpoint reuses the shared `execute_trade` path below.

---

## For the LLM Engineer

The trade-execution and portfolio logic live in `backend/app/services/` and are
**framework-agnostic** (no FastAPI imports). Use them directly — do not
re-implement validation.

### Where things live
| Module | Exports |
|---|---|
| `app.services` (package) | `execute_trade`, `TradeResult`, `TradeValidationError`, `get_portfolio_view`, `PortfolioView`, `add_watchlist_entry`, `remove_watchlist_entry`, `get_watchlist_entries` |
| `app.services.runtime` | `get_price_cache()`, `get_source()`, `configure()`, `reset()` |
| `app.services.trading` | `execute_trade(...)`, `TradeResult` |
| `app.services.portfolio` | `get_portfolio_view(...)`, `compute_portfolio_value(...)` |
| `app.services.watchlist` | async `add_watchlist_entry`, async `remove_watchlist_entry`, `get_watchlist_entries` |

### Getting the shared price cache
The cache and market-data source are created once at app startup and registered
with `services.runtime`. Read the cache anywhere:
```python
from app.services import runtime
cache = runtime.get_price_cache()          # raises if called before startup
price = cache.get_price("AAPL")            # float | None
```

### Executing an LLM-driven trade (the single shared path)
```python
from app.services import execute_trade, TradeValidationError

try:
    result = execute_trade("AAPL", 10, "buy")   # price_cache defaults to runtime cache
    # result.trade, result.position (None if sell closed it),
    # result.cash_balance, result.total_value
    outcome = result.to_dict()
except TradeValidationError as e:
    # Surface str(e) back to the LLM/user; DB is untouched on failure.
    error_message = str(e)
```
`execute_trade` is **synchronous**. It resolves the current price from the cache,
records the trade atomically via `db.record_trade` (cash + position + trade log),
and writes a `portfolio_snapshots` row immediately after. This is the exact same
function `POST /api/portfolio/trade` calls, so manual and LLM trades behave
identically. For a batch of LLM trades, call it once per trade and collect the
per-trade success/error into your `actions` payload.

### Watchlist changes from the LLM
```python
from app.services import add_watchlist_entry, remove_watchlist_entry

entry = await add_watchlist_entry("PYPL")     # async: syncs the live source
removed: bool = await remove_watchlist_entry("AAPL")
```
These are async because the market-data source's `add_ticker`/`remove_ticker`
are coroutines. If you're in a sync context, run them via `asyncio`.

### Portfolio context for the prompt
```python
from app.services import get_portfolio_view
view = get_portfolio_view()      # uses runtime cache
context = view.to_dict()         # cash, positions w/ P&L, totals — ready for the prompt
```

> Note: in unit tests you can bypass startup by calling
> `runtime.configure(price_cache=<PriceCache>, source=None)` and passing
> `price_cache=` explicitly to `execute_trade` / `get_portfolio_view`.
