# FinAlly E2E tests (Phase 5)

Playwright end-to-end suite covering the PLAN.md §12 key scenarios. Runs against
the production `finally` container with `LLM_MOCK=true` for deterministic,
network-free chat.

## One command

**Windows (primary path on this host):**

```powershell
./run-e2e.ps1            # build-if-missing, start app, run specs, tear down
./run-e2e.ps1 -Build     # force image rebuild
./run-e2e.ps1 -KeepUp    # leave the app container running for debugging
```

**macOS / Linux:**

```bash
./run-e2e.sh
./run-e2e.sh --build
./run-e2e.sh --keep-up
```

The runner: builds `finally` if absent, starts the container on a **throwaway
volume** (`finally-e2e-data`) so every run begins from the default 10-ticker /
$10k seed, waits on `GET /api/health`, installs Chromium, runs the specs against
`http://localhost:8000`, then removes the container and volume.

## CI variant (docker-compose)

Keeps browser deps out of the production image by running Playwright in the
official Playwright image against the app service by name:

```bash
docker compose -f test/docker-compose.test.yml up --build \
  --abort-on-container-exit --exit-code-from runner
docker compose -f test/docker-compose.test.yml down -v
```

The host-based runner scripts are the primary, most reliable path on Windows /
Docker Desktop; this compose file is the CI-friendly equivalent.

## Manual run against an already-running app

```bash
npm install
npx playwright install chromium
E2E_BASE_URL=http://localhost:8000 npx playwright test
```

> The specs mutate shared server state (trades, watchlist), so they run serially
> in a single worker and expect a **freshly-seeded** DB. Point them at a fresh
> container (the runner handles this) rather than a long-lived instance.

## Scenarios (specs/)

| Spec | PLAN.md §12 scenario |
|---|---|
| `01-fresh-start` | Default 10-ticker watchlist, $10k balance, connection dot connected, prices streaming/updating |
| `02-watchlist` | Add a ticker, then remove it |
| `03-buy-sell` | Buy: cash down + position appears; Sell: cash up + position clears |
| `04-visualization` | Heatmap cell renders for a held position; P&L chart has data points |
| `05-ai-chat` | Mocked chat reply; `buy 10 AAPL` executes inline + updates cash; `add PYPL` adds inline |
| `06-sse-resilience` | Prices update over a sustained window; EventSource auto-reconnects after a drop |

Selectors use the `data-testid` hooks documented in
`planning/FRONTEND_READY.md`.
