import { defineConfig, devices } from '@playwright/test';

/**
 * PodForger E2E Dev Configuration
 *
 * This configuration runs E2E tests against the existing dev stack:
 * - Frontend: localhost:3000 (dev server)
 * - Backend: localhost:8000 (dev server)
 *
 * Use this for quick local testing without full E2E infrastructure.
 * Run with: npx playwright test --config playwright-dev.config.ts
 */

// Force dev mode for database fixture
process.env.E2E_DEV_MODE = 'true';

export default defineConfig({
  testDir: './tests/e2e/specs',

  // Test execution settings
  fullyParallel: true,
  forbidOnly: false,
  retries: 0,
  workers: 4,

  // Timeouts
  timeout: 60000,
  expect: {
    timeout: 10000,
  },

  // Reporting
  reporter: [
    ['list'],
    ['html', { open: 'never', outputFolder: 'test-results-dev' }],
  ],

  // NO global setup/teardown - use existing dev stack
  // globalSetup: undefined,
  // globalTeardown: undefined,

  // Artifacts
  outputDir: 'test-results-dev/',

  use: {
    // Dev server URL
    baseURL: 'http://localhost:3000',

    // Tracing and screenshots for debugging
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'off',

    // Browser settings
    viewport: { width: 1280, height: 720 },
    actionTimeout: 15000,
    navigationTimeout: 30000,
  },

  // Browser projects - just chromium for fast testing
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
