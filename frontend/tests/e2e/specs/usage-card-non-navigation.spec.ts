import { test, expect } from "../fixtures";

/**
 * UsageCard Non-Navigation Tests
 *
 * Verifies that the UsageCard on the dashboard does NOT navigate
 * to /usage when clicked. The card should be a display-only component.
 */
test.describe("UsageCard Non-Navigation", () => {
  test.beforeEach(async ({ authenticatedPage }) => {
    // Navigate to dashboard
    await authenticatedPage.page.goto("/dashboard");

    // Wait for the usage card to be visible
    await authenticatedPage.page.waitForSelector('[data-testid="usage-card"]', {
      state: "visible",
      timeout: 10000,
    });
  });

  test("should NOT navigate to /usage when clicking the usage card", async ({
    authenticatedPage,
  }) => {
    const usageCard = authenticatedPage.page.locator('[data-testid="usage-card"]');

    // Get current URL before clicking
    const urlBeforeClick = authenticatedPage.page.url();
    expect(urlBeforeClick).toContain("/dashboard");

    // Click on the usage card
    await usageCard.click();

    // Wait a moment for any potential navigation
    await authenticatedPage.page.waitForTimeout(500);

    // Verify we're still on the dashboard
    const urlAfterClick = authenticatedPage.page.url();
    expect(urlAfterClick).toContain("/dashboard");
    expect(urlAfterClick).not.toContain("/usage");
  });

  test("should NOT have pointer cursor on the usage card", async ({
    authenticatedPage,
  }) => {
    const usageCard = authenticatedPage.page.locator('[data-testid="usage-card"]');

    // Check that the card doesn't have cursor-pointer class
    const className = await usageCard.getAttribute("class");
    expect(className).not.toContain("cursor-pointer");
  });

  test("should navigate to billing when clicking Manage Plan button", async ({
    authenticatedPage,
  }) => {
    const usageCard = authenticatedPage.page.locator('[data-testid="usage-card"]');

    // Find and click the Manage Plan button
    const manageButton = usageCard.getByRole("button", { name: /manage plan/i });

    // Check if button exists (only for paid tiers)
    if ((await manageButton.count()) > 0) {
      await manageButton.click();

      // Wait for navigation
      await authenticatedPage.page.waitForURL("**/settings/billing**", {
        timeout: 5000,
      });

      // Verify navigation to billing page
      expect(authenticatedPage.page.url()).toContain("/settings/billing");
    }
  });

  test("should navigate to billing when clicking Buy Minutes button", async ({
    authenticatedPage,
  }) => {
    const usageCard = authenticatedPage.page.locator('[data-testid="usage-card"]');

    // Find and click the Buy Minutes button
    const buyButton = usageCard.getByRole("button", { name: /buy minutes/i });

    // Check if button exists (may not be visible on all tiers)
    if ((await buyButton.count()) > 0) {
      await buyButton.click();

      // Wait for navigation
      await authenticatedPage.page.waitForURL("**/settings/billing**", {
        timeout: 5000,
      });

      // Verify navigation to billing page
      expect(authenticatedPage.page.url()).toContain("/settings/billing");
    }
  });

  test("/usage route should return 404", async ({ authenticatedPage }) => {
    // Try to navigate to /usage directly
    const response = await authenticatedPage.page.goto("/usage");

    // The page should return 404 since it's been removed
    // Note: Next.js may still show a custom 404 page with status 200
    // so we check for 404 content or that we're redirected
    const isNotFound =
      response?.status() === 404 ||
      (await authenticatedPage.page.locator("text=404").count()) > 0 ||
      (await authenticatedPage.page.locator("text=not found").count()) > 0 ||
      (await authenticatedPage.page.locator("text=This page could not be found").count()) > 0;

    expect(isNotFound).toBe(true);
  });
});
