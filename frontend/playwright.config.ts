import { defineConfig, devices } from '@playwright/test';

/**
 * PodForger E2E Test Configuration
 *
 * This configuration runs E2E tests against an isolated test stack:
 * - Frontend: localhost:3033 (separate from dev :3000)
 * - Backend: localhost:8088 (separate from dev :8000)
 * - Database: Testcontainers PostgreSQL (managed by global-setup.ts)
 *
 * The test stack is managed by global-setup.ts and global-teardown.ts,
 * NOT by Playwright's webServer option.
 */
export default defineConfig({
  testDir: './tests/e2e/specs',

  // Test execution settings
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : 4,  // Parallel workers for faster execution

  // Timeouts
  timeout: 60000,  // 60s per test (some flows are longer)
  expect: {
    timeout: 10000,
    toHaveScreenshot: {
      maxDiffPixels: 100,
      threshold: 0.2,
    },
  },

  // Reporting
  reporter: [
    ['html', { open: 'never', outputFolder: 'playwright-report' }],
    ['list'],
    ['json', { outputFile: 'test-results/results.json' }],
  ],

  // Global setup/teardown - manages E2E stack lifecycle
  globalSetup: './tests/e2e/global-setup.ts',
  globalTeardown: './tests/e2e/global-teardown.ts',

  // Artifacts
  outputDir: 'test-results/',

  use: {
    // E2E test stack URL (NOT dev server)
    baseURL: 'http://localhost:3033',

    // Tracing and screenshots for debugging
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',

    // Browser settings
    viewport: { width: 1280, height: 720 },
    actionTimeout: 15000,
    navigationTimeout: 30000,
  },

  // Browser projects
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'chromium-dark',
      use: {
        ...devices['Desktop Chrome'],
        colorScheme: 'dark',
      },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    // Disabled webkit on WSL - missing system dependencies (libgtk-4, libgraphene, etc.)
    // To enable, install: npx playwright install-deps webkit
    // {
    //   name: 'webkit',
    //   use: { ...devices['Desktop Safari'] },
    // },
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
    // Disabled Mobile Safari on WSL - uses webkit which has missing dependencies
    // {
    //   name: 'Mobile Safari',
    //   use: { ...devices['iPhone 12'] },
    // },
  ],

  // NOTE: We do NOT use webServer here because the E2E stack
  // is managed by global-setup.ts (Testcontainers + Docker Compose)
  // This allows us to:
  // 1. Use a real database (Testcontainers PostgreSQL)
  // 2. Run migrations and seed data before tests
  // 3. Completely isolate from dev environment
});
