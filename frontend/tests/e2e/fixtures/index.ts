/**
 * PodForger E2E Test Fixtures
 *
 * This module provides a complete testing toolkit for E2E tests:
 *
 * 1. Database Fixture - Direct database manipulation
 * 2. External API Mocks - Mock Stripe, Tavily, Brevo, TTS
 * 3. Test Data Factories - Generate consistent test data
 * 4. Page Helpers - Common page interactions
 *
 * Usage:
 * ```typescript
 * import { test, expect, db, factories } from '../fixtures';
 *
 * test('user can create podcast', async ({ page, db }) => {
 *   const userData = factories.createUser();
 *   await db.createVerifiedUser(userData.email, userData.password);
 *   // ... test logic
 * });
 * ```
 */

import { test as base, expect, Page } from '@playwright/test';
import {
  DatabaseFixture,
  getDatabaseFixture,
  closeDatabaseFixture,
} from './database';
import {
  setupAllExternalMocks,
  setupStripeMocks,
  setupTavilyMocks,
  setupBrevoMocks,
  setupTTSMocks,
  getSentEmails,
  clearSentEmails,
  wasEmailSentTo,
  AllMocksConfig,
} from './external-api-mocks';
import * as factories from './factories';

// Re-export factories for convenience
export { factories };
export * from './external-api-mocks';
export * from './database';

// =========================================================
// Extended Test Fixtures
// =========================================================

export interface E2EFixtures {
  /** Database fixture for direct DB manipulation */
  db: DatabaseFixture;

  /** Setup external API mocks with config */
  setupMocks: (config?: AllMocksConfig) => Promise<void>;

  /** Login helper - authenticates via real backend */
  login: (email: string, password: string) => Promise<void>;

  /** Logout helper */
  logout: () => Promise<void>;

  /** Wait for API response */
  waitForApi: (urlPattern: string | RegExp) => Promise<void>;

  /** Pre-authenticated page (creates user, logs in, returns { page, email, password }) */
  authenticatedPage: { page: Page; email: string; password: string };

  /** Login and navigate to dashboard helper */
  loginAndNavigateToDashboard: () => Promise<void>;
}

/**
 * Extended Playwright test with E2E fixtures
 */
export const test = base.extend<E2EFixtures>({
  // Database fixture - connects to E2E test database
  db: async ({}, use) => {
    const dbFixture = getDatabaseFixture();
    await dbFixture.connect();
    await use(dbFixture);
    // Don't disconnect after each test - keep connection for performance
    // Connection is closed in global-teardown.ts
  },

  // Setup external API mocks
  setupMocks: async ({ page }, use) => {
    const setup = async (config: AllMocksConfig = {}) => {
      await setupAllExternalMocks(page, config);
    };
    await use(setup);
  },

  // Login helper that uses real authentication
  login: async ({ page }, use) => {
    const loginFn = async (email: string, password: string) => {
      // In dev mode, prefix email to match what createVerifiedUser does
      const isDevMode = process.env.E2E_DEV_MODE === 'true';
      const effectiveEmail = isDevMode && !email.startsWith('e2e-dev-')
        ? `e2e-dev-${email}`
        : email;

      await page.goto('/auth/signin');

      // Wait for the form to be ready
      await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });

      // Fill credentials
      await page.locator('#email').fill(effectiveEmail);
      await page.locator('#password').fill(password);

      // Submit and wait for navigation
      await Promise.all([
        page.waitForURL(/dashboard/, { timeout: 45000 }),
        page.getByRole('button', { name: /sign in/i }).click(),
      ]);
    };
    await use(loginFn);
  },

  // Logout helper
  logout: async ({ page }, use) => {
    const logoutFn = async () => {
      await page.goto('/auth/signout');
      await page.getByRole('button', { name: /sign out|log out/i }).click();
      await page.waitForURL(/auth\/signin|\//, { timeout: 10000 });
    };
    await use(logoutFn);
  },

  // Wait for API response helper
  waitForApi: async ({ page }, use) => {
    const waitFn = async (urlPattern: string | RegExp) => {
      await page.waitForResponse(
        (response) => {
          if (typeof urlPattern === 'string') {
            return response.url().includes(urlPattern);
          }
          return urlPattern.test(response.url());
        },
        { timeout: 10000 }
      );
    };
    await use(waitFn);
  },

  // Pre-authenticated page fixture - creates a test user and logs in
  authenticatedPage: async ({ page, db }, use) => {
    // Setup mocks first
    await setupAllExternalMocks(page, {});

    // Create a test user (use password from commonPasswords in database.ts)
    const baseEmail = factories.uniqueEmail();
    const password = 'password123';

    const user = await db.createVerifiedUser(baseEmail, password, {
      firstName: 'Test',
      lastName: 'User',
      tier: 'free',
    });

    // Use the actual email from created user (may be prefixed in dev mode)
    const email = user.email;

    // Login
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });
    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);

    await Promise.all([
      page.waitForURL(/dashboard/, { timeout: 15000 }),
      page.getByRole('button', { name: /sign in/i }).click(),
    ]);

    // Provide the authenticated page with credentials
    await use({ page, email, password });
  },

  // Login and navigate to dashboard helper
  loginAndNavigateToDashboard: async ({ page, db }, use) => {
    const loginAndNav = async () => {
      // Setup mocks
      await setupAllExternalMocks(page, {});

      // Create a test user (use password from commonPasswords in database.ts)
      const baseEmail = factories.uniqueEmail();
      const password = 'password123';

      const user = await db.createVerifiedUser(baseEmail, password, {
        firstName: 'Test',
        lastName: 'User',
        tier: 'free',
      });

      // Use the actual email from created user (may be prefixed in dev mode)
      const email = user.email;

      // Login
      await page.goto('/auth/signin');
      await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });
      await page.locator('#email').fill(email);
      await page.locator('#password').fill(password);

      await Promise.all([
        page.waitForURL(/dashboard/, { timeout: 15000 }),
        page.getByRole('button', { name: /sign in/i }).click(),
      ]);
    };
    await use(loginAndNav);
  },
});

// Re-export expect
export { expect };

// =========================================================
// Page Object Base Class
// =========================================================

/**
 * Base class for Page Objects
 * Provides common utilities for page interactions
 */
export abstract class BasePage {
  constructor(protected page: Page) {}

  /**
   * Navigate to this page
   * Subclasses may override with different parameters
   */
  abstract goto(...args: unknown[]): Promise<void>;

  /**
   * Check if page is displayed
   */
  abstract isDisplayed(): Promise<boolean>;

  /**
   * Wait for page to be ready
   * Use 'load' instead of 'networkidle' to avoid timeout from polling requests
   */
  protected async waitForReady(): Promise<void> {
    await this.page.waitForLoadState('load');
  }

  /**
   * Get toast/notification message
   */
  protected async getToastMessage(): Promise<string | null> {
    const toast = this.page.locator('[role="alert"], .toast, .notification');
    if (await toast.isVisible()) {
      return toast.textContent();
    }
    return null;
  }

  /**
   * Wait for toast with specific text
   */
  protected async waitForToast(text: string | RegExp): Promise<void> {
    await this.page
      .locator('[role="alert"], .toast, .notification')
      .filter({ hasText: text })
      .waitFor({ state: 'visible', timeout: 5000 });
  }

  /**
   * Dismiss any visible toasts
   */
  protected async dismissToasts(): Promise<void> {
    const closeButtons = this.page.locator(
      '[role="alert"] button[aria-label="Close"], .toast button.close'
    );
    const count = await closeButtons.count();
    for (let i = 0; i < count; i++) {
      await closeButtons.nth(i).click();
    }
  }
}

// =========================================================
// Test Utilities
// =========================================================

/**
 * Generate a unique test ID for parallel safety
 */
export function testId(): string {
  return `${Date.now()}-${Math.random().toString(36).substring(2, 8)}`;
}

/**
 * Create a test user with unique email (parallel-safe)
 * Returns the actual email used (may be prefixed in dev mode)
 */
export async function createTestUser(
  db: DatabaseFixture,
  options: {
    tier?: string;
    firstName?: string;
    lastName?: string;
  } = {}
): Promise<{ email: string; password: string; userId: string }> {
  const baseEmail = factories.uniqueEmail();
  // Use password from commonPasswords in database.ts
  const password = 'password123';

  const user = await db.createVerifiedUser(baseEmail, password, {
    firstName: options.firstName || 'Test',
    lastName: options.lastName || 'User',
    tier: options.tier || 'free',
  });

  // Return the actual email from the created user (may be prefixed in dev mode)
  return {
    email: user.email,
    password,
    userId: user.user_id,
  };
}

/**
 * Wait for element with retry
 */
export async function waitForElement(
  page: Page,
  selector: string,
  options: { timeout?: number; state?: 'visible' | 'hidden' | 'attached' } = {}
): Promise<boolean> {
  try {
    await page.waitForSelector(selector, {
      timeout: options.timeout || 5000,
      state: options.state || 'visible',
    });
    return true;
  } catch {
    return false;
  }
}

/**
 * Take a screenshot with descriptive name
 */
export async function screenshot(
  page: Page,
  name: string,
  fullPage: boolean = false
): Promise<void> {
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  await page.screenshot({
    path: `test-results/screenshots/${name}-${timestamp}.png`,
    fullPage,
  });
}

// =========================================================
// Email Utilities (for Brevo mock)
// =========================================================

export const emailUtils = {
  getSentEmails,
  clearSentEmails,
  wasEmailSentTo,
};
