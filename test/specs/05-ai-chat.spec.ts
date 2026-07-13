import { test, expect } from '@playwright/test';
import { openApp, readCash, waitForPriceTick } from './helpers';

/**
 * PLAN.md §12: AI chat (mocked) — send a message, receive a response, trade
 * execution appears inline. LLM_MOCK=true makes replies deterministic
 * (see planning/LLM_READY.md).
 */
test.describe('AI chat (mocked)', () => {
  async function ensureChatOpen(page) {
    // chat-toggle is present in both collapsed and expanded states.
    if (!(await page.getByTestId('chat-input').isVisible().catch(() => false))) {
      await page.getByTestId('chat-toggle').click();
    }
    await expect(page.getByTestId('chat-input')).toBeVisible();
  }

  test('plain message gets an assistant reply', async ({ page }) => {
    await openApp(page);
    await ensureChatOpen(page);

    await page.getByTestId('chat-input').fill('hello there');
    await page.getByTestId('chat-send').click();

    // User message echoes, then an assistant reply arrives.
    await expect(
      page.locator('[data-testid="chat-message"][data-role="assistant"]'),
    ).toHaveCount(1, { timeout: 20_000 });
    const assistant = page
      .locator('[data-testid="chat-message"][data-role="assistant"]')
      .last();
    await expect(assistant).toContainText(/FinAlly mock/i);
  });

  test('chat "buy 10 AAPL" executes a trade shown inline and updates cash', async ({ page }) => {
    await openApp(page);
    await waitForPriceTick(page, 'AAPL');
    await ensureChatOpen(page);

    const cashBefore = await readCash(page);

    await page.getByTestId('chat-input').fill('buy 10 AAPL');
    await page.getByTestId('chat-send').click();

    // Inline trade-action confirmation with executed status.
    const tradeAction = page
      .locator('[data-testid="chat-trade-action"]')
      .last();
    await expect(tradeAction).toBeVisible({ timeout: 20_000 });
    await expect(tradeAction).toHaveAttribute('data-status', 'executed');
    await expect(tradeAction).toContainText('AAPL');

    // Position appears and cash decreases.
    await expect(
      page.locator('[data-testid="position-row"][data-ticker="AAPL"]'),
    ).toBeVisible({ timeout: 15_000 });
    await expect.poll(async () => readCash(page), { timeout: 15_000 }).toBeLessThan(cashBefore);
  });

  test('chat "add PYPL to watchlist" adds a watchlist row inline', async ({ page }) => {
    await openApp(page);
    await ensureChatOpen(page);

    const rowSel = '[data-testid="watchlist-row"][data-ticker="PYPL"]';
    if (await page.locator(rowSel).count()) {
      await page.getByTestId('watchlist-remove-PYPL').click();
      await expect(page.locator(rowSel)).toHaveCount(0);
    }

    await page.getByTestId('chat-input').fill('add PYPL to watchlist');
    await page.getByTestId('chat-send').click();

    const wlAction = page.locator('[data-testid="chat-watchlist-action"]').last();
    await expect(wlAction).toBeVisible({ timeout: 20_000 });
    await expect(wlAction).toHaveAttribute('data-status', 'executed');

    await expect(page.locator(rowSel)).toBeVisible({ timeout: 15_000 });
  });
});
