# E2E_ISSUES — Playwright End-to-End Findings (Phase 5)

Owner: Integration Tester. Each entry: scenario, expected vs actual, repro,
logs, owning role (Database / Backend API / LLM / Frontend / DevOps), status
(open / fixed / verified). Issues are closed only after a green re-run.

## Suite status

**ALL GREEN.** 13 tests, 1 worker, ~30s, from a freshly-seeded `finally`
container (`LLM_MOCK=true`, simulator market data). Every PLAN.md §12 key
scenario passes.

| # | Scenario (spec) | Result |
|---|---|---|
| 1 | Fresh start: 10-ticker watchlist, $10k, connected, prices stream (`01-fresh-start`) | PASS |
| 2 | Watchlist add + remove (`02-watchlist`) | PASS |
| 3 | Buy → cash down + position; Sell → cash up + position clears (`03-buy-sell`) | PASS |
| 4 | Heatmap cell + P&L chart data points (`04-visualization`) | PASS |
| 5 | Mocked chat reply + inline trade exec + inline watchlist add (`05-ai-chat`) | PASS |
| 6 | Prices update sustained; EventSource auto-reconnect (`06-sse-resilience`) | PASS |

## Open issues

_None._ No product defects were found across Database, Backend API, LLM,
Frontend, or DevOps during E2E. Upstream contracts in `API_READY.md`,
`LLM_READY.md`, `FRONTEND_READY.md`, and `DEVOPS_READY.md` held exactly as
documented.

## Notes / test-mechanics decisions (no code changes required from other roles)

- **SSE reconnect assertion:** Playwright route interception does not tear down
  an already-open EventSource socket mid-stream. The reconnect test aborts the
  `**/api/stream/prices` route and reloads so the client's EventSource is (re)born
  under the failing route, asserts the `connection-dot` leaves `connected`, then
  unroutes and asserts it returns to `connected` and prices resume. This exercises
  the frontend's native retry (server sends `retry: 1000`) without needing to
  bounce the container. This was a test-side adjustment only.
- **Fresh-seed requirement:** specs mutate shared server state and run serially
  in one worker. The runner scripts (`test/run-e2e.ps1` / `.sh`) start the
  container on a throwaway volume so each full run begins from the default
  10-ticker / $10k seed. Do not point the suite at a long-lived, dirtied DB.
