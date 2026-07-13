import { test, expect } from '@playwright/test';
import { openApp, readCash, waitForPriceTick, parseMoney } from './helpers';

/**
 * PLAN.md §12:
 *  - Buy shares: cash decreases, position appears, portfolio updates.
 *  - Sell shares: cash increases, position updates or disappears.
 *
 * Runs as one flow so buy sets up the state the sell consumes.
 */
test.describe('Trade bar buy/sell', () => {
  test('buy decreases cash and creates a position; sell increases cash and clears it', async ({
    page,
  }) => {
    await openApp(page);
    await waitForPriceTick(page, 'AAPL');

    const TICKER = 'AAPL';
    const QTY = 5;
    const posRowSel = `[data-testid="position-row"][data-ticker="${TICKER}"]`;

    const cashBefore = await readCash(page);
    expect(cashBefore).toBeGreaterThan(0);

    // --- BUY ---
    await page.getByTestId('trade-ticker-input').fill(TICKER);
    await page.getByTestId('trade-qty-input').fill(String(QTY));
    await page.getByTestId('trade-buy-button').click();

    // Position row appears.
    await expect(page.locator(posRowSel)).toBeVisible({ timeout: 15_000 });

    // Cash decreased (portfolio polls every 5s; poll the header).
    await expect
      .poll(async () => readCash(page), { timeout: 15_000 })
      .toBeLessThan(cashBefore);

    const cashAfterBuy = await readCash(page);
    expect(cashAfterBuy).toBeLessThan(cashBefore);

    // --- SELL the same quantity ---
    await page.getByTestId('trade-ticker-input').fill(TICKER);
    await page.getByTestId('trade-qty-input').fill(String(QTY));
    await page.getByTestId('trade-sell-button').click();

    // Cash increases back above the post-buy level.
    await expect
      .poll(async () => readCash(page), { timeout: 15_000 })
      .toBeGreaterThan(cashAfterBuy);

    // Position updates or disappears — selling the full quantity clears the row.
    await expect(page.locator(posRowSel)).toHaveCount(0, { timeout: 15_000 });
  });
});
