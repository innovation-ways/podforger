/**
 * Re-export fixtures from parent directory
 * Tests in specs/ import from '../fixtures' which resolves here
 */
export { test, expect } from '../fixtures';

import type { Page } from '@playwright/test';

/**
 * Fixture helpers for E2E tests
 */
export const fixtures = {
  /**
   * Login as test user
   * Uses the mock API routes configured in fixtures.ts
   */
  async login(page: Page) {
    // Navigate to login page
    await page.goto('/auth/signin');

    // Fill in credentials
    await page.getByLabel(/email/i).fill('test@example.com');
    await page.getByLabel(/password/i).fill('password123');

    // Submit form
    await page.getByRole('button', { name: /sign in|log in/i }).click();

    // Wait for redirect to dashboard
    await page.waitForURL(/dashboard|\//, { timeout: 10000 });
  },

  /**
   * Login as a specific user
   */
  async loginAs(page: Page, email: string, password: string) {
    await page.goto('/auth/signin');
    // Wait for the form to be visible
    await page.waitForSelector('#email', { timeout: 10000 });
    // Use ID selectors for more reliability
    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });
  },

  /**
   * Logout current user
   */
  async logout(page: Page) {
    await page.goto('/auth/signout');
    await page.getByRole('button', { name: /sign out|log out/i }).click();
    await page.waitForURL(/auth\/signin|login|\//, { timeout: 10000 });
  },
};
