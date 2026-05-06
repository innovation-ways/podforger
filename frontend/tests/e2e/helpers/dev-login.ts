/**
 * Dev-mode login helper
 *
 * Uses the demo user for quick authentication in dev mode testing.
 * For full E2E tests, use the proper fixtures with database creation.
 */

import { Page } from "@playwright/test";

// Demo user credentials (seeded in dev database and E2E database)
// E2E seed uses password123 which has a verified bcrypt hash
export const DEMO_USER = {
  email: "demo@podforger.dev",
  password: "password123",
};

/**
 * Login using demo user credentials
 * Works against the dev database with pre-seeded demo user
 */
export async function loginAsDemoUser(page: Page): Promise<void> {
  await page.goto("/auth/signin");

  // Wait for the form to be ready
  await page.waitForSelector('input[placeholder="you@example.com"]', {
    state: "visible",
    timeout: 10000,
  });

  // Fill credentials
  await page.fill('input[placeholder="you@example.com"]', DEMO_USER.email);
  await page.fill('input[type="password"]', DEMO_USER.password);

  // Submit
  await page.getByRole("button", { name: /sign in/i }).click();

  // Wait for dashboard or navigation to complete
  await page.waitForURL(/dashboard/, { timeout: 15000 });
}

/**
 * Login with custom credentials
 */
export async function loginAs(
  page: Page,
  email: string,
  password: string
): Promise<void> {
  await page.goto("/auth/signin");

  // Wait for the form to be ready
  await page.waitForSelector('input[placeholder="you@example.com"]', {
    state: "visible",
    timeout: 10000,
  });

  // Fill credentials
  await page.fill('input[placeholder="you@example.com"]', email);
  await page.fill('input[type="password"]', password);

  // Submit
  await page.getByRole("button", { name: /sign in/i }).click();

  // Wait for dashboard or navigation to complete
  await page.waitForURL(/dashboard/, { timeout: 15000 });
}
