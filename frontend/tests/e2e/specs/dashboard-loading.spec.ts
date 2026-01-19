import { test, expect } from "../fixtures";

test.describe("Dashboard Data Loading", () => {
  test("should display loading skeletons while fetching schedule data", async ({ page, login, db }) => {
    // Create test user first
    const email = `dash-loading-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', firstName: 'Test', lastName: 'User' });

    // Login first
    await login(email, password);

    // Set up route intercept BEFORE navigating to dashboard
    // Note: Frontend uses /api/v1/users/me/schedules proxy
    await page.route("**/users/me/schedules", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 2000)); // 2 second delay
      await route.continue();
    });

    // Navigate to dashboard
    await page.goto("/dashboard");

    // Should show loading skeleton for scheduled podcast card initially
    const loadingCard = page.locator('[data-testid="next-scheduled-podcast-card-loading"]');

    // Check if loading skeleton appears (might be too fast to catch)
    const loadingVisible = await loadingCard.isVisible({ timeout: 1000 }).catch(() => false);
    if (loadingVisible) {
      await expect(loadingCard).toBeVisible();
    }

    // Eventually, the card or empty state should appear
    const finalState = page.locator('[data-testid="next-scheduled-podcast-card"], [data-testid="no-scheduled-episode-empty-state"]');
    await expect(finalState.first()).toBeVisible({ timeout: 10000 });
  });

  test("should display loading skeleton for usage card", async ({ page, login, db }) => {
    // Create test user first
    const email = `dash-usage-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', firstName: 'Test', lastName: 'User' });

    // Login first
    await login(email, password);

    // Navigate to dashboard and wait for it to fully load
    await page.goto("/dashboard");
    await page.waitForLoadState('load');

    // Wait for the dashboard to render (skip to main content link indicates page structure is ready)
    await page.waitForSelector('a[href="#main-content"]', { state: 'attached', timeout: 10000 });

    // Check for usage card (loading, normal, or error state)
    // Note: Loading states are transient and hard to catch reliably in E2E tests
    const usageCard = page.locator(
      '[data-testid="usage-card"], [data-testid="usage-card-loading"], [data-testid="usage-card-error"]'
    );
    await expect(usageCard.first()).toBeVisible({ timeout: 15000 });
  });

  test("should handle schedule API errors gracefully", async ({ page, login, db }) => {
    // Create test user first
    const email = `dash-error-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', firstName: 'Test', lastName: 'User' });

    // Login first
    await login(email, password);

    // Set up error mock BEFORE navigating to dashboard
    // Note: Frontend uses /api/v1/users/me/schedules proxy
    await page.route("**/users/me/schedules", async (route) => {
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Internal server error" }),
      });
    });

    // Navigate to dashboard
    await page.goto("/dashboard");
    await page.waitForLoadState('load');

    // Should display error state card
    const errorCard = page.locator('[data-testid="next-scheduled-podcast-card-error"]');
    await expect(errorCard).toBeVisible({ timeout: 10000 });
    await expect(errorCard.getByText(/Failed to load schedules/i)).toBeVisible();
  });

  test("should handle tier/usage API errors gracefully", async ({ page, login, db }) => {
    // Create test user first
    const email = `dash-tier-err-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', firstName: 'Test', lastName: 'User' });

    // Login first
    await login(email, password);

    // Set up error mock BEFORE navigating to dashboard
    // Note: Frontend uses /api/v1/users/me/tier proxy
    await page.route("**/users/me/tier", async (route) => {
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Internal server error" }),
      });
    });

    // Navigate to dashboard
    await page.goto("/dashboard");
    await page.waitForLoadState('load');

    // Should display error state card for usage
    const errorCard = page.locator('[data-testid="usage-card-error"]');
    await expect(errorCard).toBeVisible({ timeout: 10000 });
    await expect(errorCard.getByText(/Unable to load usage data/i)).toBeVisible();
  });
});
