# FRONTEND_READY — Next.js Trading Workstation (Phase 3)

Status: **READY**. The full `frontend/` SPA is built, type-checks clean
(`tsc --noEmit`), all 31 component/hook unit tests pass (`npm test`), and
`npm run build` produces a warning-free static export.

## What it is

A self-contained Next.js 15 (App Router) + TypeScript + Tailwind SPA, configured
as a **static export** (`output: 'export'`). It talks to the backend only via
same-origin `/api/*` REST and the `/api/stream/prices` SSE stream — no CORS, no
hardcoded host, no Node runtime.

## Build & output (for DevOps)

```bash
cd frontend
npm install         # installs deps (Next 15.5.20, React 19, recharts 2.15)
npm run build       # produces the static export
```

- **Static export lands in `frontend/out/`.** Copy the *contents* of `out/`
  into the backend's `static/` directory in the Dockerfile's final stage.
- `out/index.html` is the SPA entry point; `out/_next/…` holds the hashed JS/CSS
  chunks; `out/404.html` is the not-found page.
- The build runs with `eslint.ignoreDuringBuilds: true` so lint never breaks the
  image build. TypeScript type errors **do** still fail the build (intentional).
- No environment variables are needed at build or run time — all API paths are
  relative.

### Dev proxy (local only)

`next.config.mjs` adds a rewrite proxying `/api/*` → `http://localhost:8000` **only
when `NODE_ENV=development`** (i.e. `npm run dev`). The production/export build
omits it entirely, so the export bundle is warning-free and calls relative
`/api/*` exactly as it will behind FastAPI.

## Tests

```bash
cd frontend
npm test            # 31 tests, 7 suites — jest + React Testing Library (jsdom)
```

Jest runs through `next/jest` (same SWC transform as the build). `src/test-utils.tsx`
provides a `FakeEventSource` + `renderWithMarket()` helper to drive SSE ticks
deterministically. Coverage: price-flash on change, SSE connect/reconnect/
disconnect + sparkline accumulation, watchlist render/select/add/remove, live P&L
recomputation, chat render + loading + inline action confirmations, trade
validation + submit, header live totals + connection dot.

## Contracts consumed (exactly as documented)

- **SSE** `/api/stream/prices` via native `EventSource`: event `data` is a JSON
  object keyed by ticker, each `{ticker, price, previous_price, timestamp,
  change, change_percent, direction}`. Reconnection is EventSource-native;
  the header dot reflects connected / reconnecting / disconnected.
- **REST** (from `API_READY.md` / `LLM_READY.md`):
  - `GET /api/portfolio` → `{cash_balance, positions[], holdings_value,
    total_value, total_cost_basis, total_unrealized_pnl,
    total_unrealized_pnl_percent}`.
  - `POST /api/portfolio/trade` `{ticker, quantity, side}` → 201 `{trade,
    position, cash_balance, total_value}`. 400 `{detail}` on validation failure
    (surfaced in the trade bar); 422 on schema violation.
  - `GET /api/portfolio/history` → `[{total_value, recorded_at}]` (oldest-first).
  - `GET /api/watchlist` → `[{ticker, price, previous_price, change,
    change_percent, direction, added_at}]`.
  - `POST /api/watchlist` `{ticker}` → 201 entry. `DELETE /api/watchlist/{ticker}`
    → `{removed, ticker}` (404 if absent).
  - `POST /api/chat` `{message}` → `{message, actions}` where `actions` is
    `null` or `{trades[], watchlist_changes[]}`. Trade actions carry
    `status` (`executed`/`failed`) + optional `price`/`error`; watchlist actions
    carry `status` (`executed`/`noop`/`failed`) + optional `error`. All rendered
    inline as confirmations.

## Panels delivered (PLAN.md §10)

Header (live total value, cash, connection dot) · Watchlist (price flash,
change %, frontend-accumulated sparkline) · Main chart (selected ticker,
recharts area) · Trade bar · Positions table (live P&L) · Portfolio heatmap
(recharts treemap, sized by weight, colored by P&L) · P&L chart (recharts line
from history) · Collapsible AI chat sidebar (history, loading dots, inline
action confirmations).

## data-testid reference (for the Integration Tester)

Header / status:
- `header`, `header-total-value`, `header-total-pnl`, `header-cash-balance`
- `connection-dot` — also has `data-status="connected|reconnecting|disconnected"`

Watchlist:
- `watchlist`, `watchlist-add-input`, `watchlist-add-button`, `watchlist-error`
- `watchlist-row` — repeated; each has `data-ticker="AAPL"` and
  `data-selected="true|false"`
- `price-<TICKER>` (e.g. `price-AAPL`) — the flashing price cell; also carries
  `data-flash="up|down|none"`
- `change-<TICKER>` — daily change % cell
- `sparkline` — repeated (one per row)
- `watchlist-remove-<TICKER>` — the row's × button

Main chart:
- `main-chart` (carries `data-ticker`), `main-chart-price`

Trade bar:
- `trade-bar`, `trade-ticker-input`, `trade-qty-input`, `trade-buy-button`,
  `trade-sell-button`, `trade-estimate`, `trade-message`

Positions:
- `positions-table`
- `position-row` — repeated; each has `data-ticker`
- `position-price-<TICKER>`, `position-pnl-<TICKER>`

Portfolio heatmap:
- `portfolio-heatmap`, `heatmap-cell-<TICKER>`

P&L chart:
- `pnl-chart`

Chat:
- `chat-panel`, `chat-toggle` (present in both collapsed and expanded states),
  `chat-messages`, `chat-input`, `chat-send`, `chat-loading`
- `chat-message` — repeated; each has `data-role="user|assistant"`
- `chat-actions`, `chat-trade-action` (has `data-status`), `chat-watchlist-action`
  (has `data-status`)

## Assumptions / notes

- **Selected ticker** defaults to the first watchlist entry once the watchlist
  loads; clicking a watchlist row or a positions row changes it.
- **Live valuation:** positions table and heatmap recompute P&L from the live SSE
  price when available, falling back to the server-computed figures between
  portfolio polls. Portfolio (`/api/portfolio`) is polled every 5s and history
  every 15s; the SSE stream drives per-tick price/flash/sparkline independently.
- **Sparklines & main chart** are accumulated on the frontend from the SSE stream
  since page load (per PLAN.md) — they start empty and fill in progressively.
  There is no historical price endpoint, so a fresh page shows "Accumulating…"
  until ≥2 ticks arrive.
- **Trades are instant, no confirmation dialog.** Errors from the backend (e.g.
  insufficient cash/shares) render inline in the trade bar; the DB is untouched
  on failure per the backend contract.
- **Charting lib:** recharts (already in `package.json`). Treemap for the
  heatmap, area/line for the charts, and a hand-rolled inline SVG for the
  per-row sparklines (cheap enough to render every tick).
- Next was pinned to **15.5.20** (patched) rather than 15.1.6 to clear the
  published Next.js security advisory; React 19, recharts 2.15.0.
