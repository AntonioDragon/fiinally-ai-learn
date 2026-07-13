import { Page, expect, APIRequestContext } from '@playwright/test';

export const DEFAULT_TICKERS = [
  'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA',
  'NVDA', 'META', 'JPM', 'V', 'NFLX',
];

/** Parse a currency/number string like "$8,149.90" or "-1.23%" into a number. */
export function parseMoney(text: string | null): number {
  if (!text) return NaN;
  const cleaned = text.replace(/[^0-9.-]/g, '');
  return parseFloat(cleaned);
}

/** Wait for the backend health endpoint to report ok (belt-and-suspenders; the
 *  runner already gates on this, but a fresh navigation may race the first load). */
export async function waitForHealth(request: APIRequestContext, timeoutMs = 30_000) {
  const deadline = Date.now() + timeoutMs;
  let lastErr: unknown;
  while (Date.now() < deadline) {
    try {
      const res = await request.get('/api/health');
      if (res.ok()) {
        const body = await res.json();
        if (body.status === 'ok') return;
      }
    } catch (e) {
      lastErr = e;
    }
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error(`Backend never became healthy: ${String(lastErr)}`);
}

/** Load the SPA and wait until the watchlist has hydrated with its rows. */
export async function openApp(page: Page) {
  await page.goto('/');
  await expect(page.getByTestId('watchlist')).toBeVisible();
  // Default seed = 10 rows.
  await expect
    .poll(async () => page.getByTestId('watchlist-row').count(), { timeout: 20_000 })
    .toBeGreaterThanOrEqual(10);
}

/** Wait for at least one price tick to arrive for the given ticker (SSE-driven). */
export async function waitForPriceTick(page: Page, ticker: string) {
  const priceCell = page.getByTestId(`price-${ticker}`);
  await expect(priceCell).toBeVisible();
  await expect
    .poll(async () => parseMoney(await priceCell.textContent()), { timeout: 20_000 })
    .toBeGreaterThan(0);
}

/** Read the header cash balance as a number. */
export async function readCash(page: Page): Promise<number> {
  const txt = await page.getByTestId('header-cash-balance').textContent();
  return parseMoney(txt);
}

/** Wait until the connection dot reports "connected". */
export async function waitForConnected(page: Page) {
  await expect
    .poll(async () => page.getByTestId('connection-dot').getAttribute('data-status'), {
      timeout: 20_000,
    })
    .toBe('connected');
}
