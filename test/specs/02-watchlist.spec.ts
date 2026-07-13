import { test, expect } from '@playwright/test';
import { openApp } from './helpers';

/**
 * PLAN.md §12: Add and remove a ticker from the watchlist.
 */
test.describe('Watchlist CRUD', () => {
  test('add a ticker then remove it', async ({ page }) => {
    await openApp(page);

    const NEW_TICKER = 'PYPL';
    const rowSel = `[data-testid="watchlist-row"][data-ticker="${NEW_TICKER}"]`;

    // Ensure a clean starting point (PYPL not already present from a prior run).
    if (await page.locator(rowSel).count()) {
      await page.getByTestId(`watchlist-remove-${NEW_TICKER}`).click();
      await expect(page.locator(rowSel)).toHaveCount(0);
    }

    const before = await page.getByTestId('watchlist-row').count();

    // --- ADD ---
    await page.getByTestId('watchlist-add-input').fill(NEW_TICKER);
    await page.getByTestId('watchlist-add-button').click();

    await expect(page.locator(rowSel)).toBeVisible();
    await expect(page.getByTestId('watchlist-row')).toHaveCount(before + 1);

    // The new row eventually gets a live price from the stream.
    await expect(page.getByTestId(`price-${NEW_TICKER}`)).toBeVisible();

    // --- REMOVE ---
    await page.getByTestId(`watchlist-remove-${NEW_TICKER}`).click();
    await expect(page.locator(rowSel)).toHaveCount(0);
    await expect(page.getByTestId('watchlist-row')).toHaveCount(before);
  });
});
