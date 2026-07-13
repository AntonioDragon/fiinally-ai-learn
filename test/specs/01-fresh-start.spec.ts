import { test, expect } from '@playwright/test';
import {
  DEFAULT_TICKERS,
  openApp,
  waitForHealth,
  waitForConnected,
  parseMoney,
} from './helpers';

/**
 * PLAN.md §12: Fresh start — default 10-ticker watchlist appears, $10k balance
 * shown, prices are streaming.
 */
test.describe('Fresh start', () => {
  test('backend is healthy before the browser drives it', async ({ request }) => {
    await waitForHealth(request);
  });

  test('default 10-ticker watchlist appears', async ({ page }) => {
    await openApp(page);
    const rows = page.getByTestId('watchlist-row');
    await expect(rows).toHaveCount(DEFAULT_TICKERS.length);
    for (const ticker of DEFAULT_TICKERS) {
      await expect(
        page.locator(`[data-testid="watchlist-row"][data-ticker="${ticker}"]`),
      ).toBeVisible();
    }
  });

  test('$10,000 cash balance shown on fresh seed', async ({ page }) => {
    await openApp(page);
    await expect
      .poll(async () => parseMoney(await page.getByTestId('header-cash-balance').textContent()), {
        timeout: 15_000,
      })
      .toBe(10000);
  });

  test('connection dot reports connected and prices stream', async ({ page }) => {
    await openApp(page);
    await waitForConnected(page);

    // Every default ticker eventually shows a positive price from the SSE stream.
    for (const ticker of DEFAULT_TICKERS) {
      const cell = page.getByTestId(`price-${ticker}`);
      await expect(cell).toBeVisible();
      await expect
        .poll(async () => parseMoney(await cell.textContent()), { timeout: 20_000 })
        .toBeGreaterThan(0);
    }
  });

  test('prices update over time (SSE ticks change a price)', async ({ page }) => {
    await openApp(page);
    await waitForConnected(page);

    const cell = page.getByTestId('price-AAPL');
    await expect(cell).toBeVisible();
    await expect
      .poll(async () => parseMoney(await cell.textContent()), { timeout: 20_000 })
      .toBeGreaterThan(0);

    const first = parseMoney(await cell.textContent());
    // GBM sim updates ~every 500ms; within a few seconds the price should move
    // or at least flash. Poll for a change in either the value or the flash attr.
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
