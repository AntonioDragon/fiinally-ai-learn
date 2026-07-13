import { test, expect } from '@playwright/test';
import { openApp, waitForConnected, parseMoney } from './helpers';

/**
 * PLAN.md §12: SSE resilience — prices update over time; on transient loss the
 * EventSource auto-reconnects (retry: 1000 directive from the server).
 */
test.describe('SSE resilience', () => {
  test('prices keep updating over a sustained window', async ({ page }) => {
    await openApp(page);
    await waitForConnected(page);

    const cell = page.getByTestId('price-MSFT');
    await expect
      .poll(async () => parseMoney(await cell.textContent()), { timeout: 20_000 })
      .toBeGreaterThan(0);

    // Sample the price several times; at least one change should occur across
    // a few seconds of streaming (GBM sim, ~500ms cadence).
    const samples = new Set<number>();
    for (let i = 0; i < 12; i++) {
      samples.add(parseMoney(await cell.textContent()));
      await page.waitForTimeout(500);
    }
    expect(samples.size).toBeGreaterThan(1);
  });

  test('EventSource auto-reconnects after a simulated network drop', async ({ page, context }) => {
    // Establish that the app connects normally first.
    await openApp(page);
    await waitForConnected(page);

    const dot = page.getByTestId('connection-dot');

    // Simulate a network drop by aborting the stream route, then reload so the
    // page's EventSource is (re)born under the failing route. A native
    // EventSource that cannot connect stays non-"connected" (error → reconnecting
    // / disconnected). Playwright route interception does not tear down an
    // already-open SSE socket, so a reload is the reliable way to force the
    // failure through the client's error handler.
    await context.route('**/api/stream/prices', (route) => route.abort());
    await page.reload();
    await expect(page.getByTestId('watchlist')).toBeVisible();

    // The dot must not be "connected" while the stream is unreachable.
    await expect
      .poll(async () => dot.getAttribute('data-status'), { timeout: 25_000 })
      .not.toBe('connected');

    // Restore the network; the client's EventSource retries on its own (server
    // sends `retry: 1000`) and the dot returns to "connected".
    await context.unroute('**/api/stream/prices');
    await expect
      .poll(async () => dot.getAttribute('data-status'), { timeout: 30_000 })
      .toBe('connected');

    // And prices resume moving after reconnection.
    const cell = page.getByTestId('price-AAPL');
    await expect
      .poll(async () => parseMoney(await cell.textContent()), { timeout: 20_000 })
      .toBeGreaterThan(0);
    const first = parseMoney(await cell.textContent());
    await expect
      .poll(
        async () => {
          const v = parseMoney(await cell.textContent());
          const flash = await cell.getAttribute('data-flash');
          return v !== first || flash === 'up' || flash === 'down';
        },
        { timeout: 20_000 },
      )
      .toBe(true);
  });
});
