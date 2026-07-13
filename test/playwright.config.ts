import { defineConfig, devices } from '@playwright/test';

/**
 * Playwright config for the FinAlly E2E suite.
 *
 * Target: the running `finally` container (LLM_MOCK=true) on http://localhost:8000.
 * The base URL can be overridden with E2E_BASE_URL (e.g. when addressing the app
 * service by name from inside docker-compose.test.yml).
 *
 * These specs mutate shared server state (trades, watchlist). They must run
 * serially in a single worker against a freshly-seeded database. The runner
 * scripts (`run-e2e.*`) start the container on a throwaway volume so every run
 * begins from the default 10-ticker / $10k seed.
 */
const BASE_URL = process.env.E2E_BASE_URL || 'http://localhost:8000';

export default defineConfig({
  testDir: './specs',
  // Server state is global and shared: run everything in order, one worker.
  fullyParallel: false,
  workers: 1,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  timeout: 60_000,
  expect: { timeout: 15_000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    actionTimeout: 15_000,
    navigationTimeout: 30_000,
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
