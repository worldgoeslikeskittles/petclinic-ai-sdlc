import { defineConfig, devices } from '@playwright/test';

/**
 * Acceptance tests run against a deployed environment.
 * BASE_URL: default stage (http://stage.petclinic.localhost), e.g. BASE_URL=http://petclinic.localhost for prod.
 */
export default defineConfig({
  testDir: './tests',
  timeout: 30_000,
  expect: { timeout: 5_000 },
  fullyParallel: false,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: process.env.BASE_URL ?? 'http://stage.petclinic.localhost',
    locale: 'en-US',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
