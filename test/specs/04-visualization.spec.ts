import { test, expect } from '@playwright/test';
import { openApp, readCash, waitForPriceTick } from './helpers';

/**
 * PLAN.md §12: Portfolio visualization — heatmap renders (with a position
 * present) and the P&L chart has data points.
 */
test.describe('Portfolio visualization', () => {
  test('heatmap renders a cell for a held position and P&L chart has data', async ({ page }) => {
    await openApp(page);
    await waitForPriceTick(page, 'NVDA');

    const TICKER = 'NVDA';
    const QTY = 3;

    // Establish a position so the heatmap has something to draw.
    const cashBefore = await readCash(page);
    await page.getByTestId('trade-ticker-input').fill(TICKER);
    await page.getByTestId('trade-qty-input').fill(String(QTY));
    await page.getByTestId('trade-buy-button').click();

    await expect(
      page.locator(`[data-testid="position-row"][data-ticker="${TICKER}"]`),
    ).toBeVisible({ timeout: 15_000 });
    await expect.poll(async () => readCash(page), { timeout: 15_000 }).toBeLessThan(cashBefore);

    // --- Heatmap ---
    await expect(page.getByTestId('portfolio-heatmap')).toBeVisible();
    await expect(page.getByTestId(`heatmap-cell-${TICKER}`)).toBeVisible({ timeout: 15_000 });

    // --- P&L chart has data points ---
    const pnlChart = page.getByTestId('pnl-chart');
    await expect(pnlChart).toBeVisible();
    // recharts renders <path>/<circle>/<rect> SVG elements once data exists.
    // A trade forces an immediate portfolio_snapshot, so history is non-empty.
    await expect
      .poll(
        async () => pnlChart.locator('svg path, svg circle, svg rect').count(),
        { timeout: 20_000 },
      )
      .toBeGreaterThan(0);
  });
});
