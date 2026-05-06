import { defineConfig, devices } from '@playwright/test';

/**
 * PodForger E2E Test Configuration - DEV MODE
 *
 * This configuration runs E2E tests against the DEVELOPMENT stack:
 * - Frontend: localhost:3000 (dev server)
 * - Backend: localhost:8000 (dev server)
 * - Database: Dev database (localhost:5432)
 *
 * USE THIS FOR:
 * - Fast test development and debugging
 * - Quick iteration on test fixes
 *
 * DO NOT USE FOR:
 * - CI/CD pipelines
 * - Final test verification (use `make e2e` instead)
 *
 * Usage:
 *   npx playwright test --config=playwright.dev.config.ts
 *   npx playwright test --config=playwright.dev.config.ts auth-login.spec.ts
 */
export default defineConfig({
  testDir: './tests/e2e/specs',

  // Test execution settings - lower parallelism for dev
  fullyParallel: true,
  forbidOnly: false,
  retries: 0,
  workers: 2,  // Lower workers for dev machine

  // Timeouts
  timeout: 60000,
  expect: {
    timeout: 10000,
  },

  // Reporting - simpler for dev
  reporter: [
    ['list'],
    ['html', { open: 'never', outputFolder: 'playwright-report-dev' }],
  ],

  // NO global setup/teardown - use existing dev stack
  // globalSetup: undefined,
  // globalTeardown: undefined,

  // Artifacts
  outputDir: 'test-results-dev/',

  use: {
    // DEV stack URLs (NOT E2E isolated stack)
    baseURL: 'http://localhost:3000',

    // Tracing and screenshots for debugging
    trace: 'on',  // Always trace in dev for debugging
    screenshot: 'on',
    video: 'retain-on-failure',

    // Browser settings
    viewport: { width: 1280, height: 720 },
    actionTimeout: 15000,
    navigationTimeout: 30000,
  },

  // Just chromium for fast dev iteration
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
