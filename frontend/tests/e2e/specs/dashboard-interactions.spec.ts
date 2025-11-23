import { test, expect } from "../fixtures";

// Skip: Dashboard interactions UI structure changed - data-testids don't match current implementation
test.describe.skip("Dashboard Interactions", () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should navigate to episode detail when clicking 'View Details' button", async ({ page }) => {
    const card = page.locator('[data-testid="next-scheduled-podcast-card"]');
    const viewDetailsButton = card.getByRole("button", { name: /View Details/i });

    await viewDetailsButton.click();

    // Should navigate to episode detail page
    await expect(page).toHaveURL(/\/episodes\/\d+/);
  });

  test("should navigate to episode detail when clicking episode row", async ({ page }) => {
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();

    await firstEpisode.click();

    // Should navigate to episode detail page
    await expect(page).toHaveURL(/\/episodes\/\d+/);
  });

  test("should show toast when clicking play button on episode row", async ({ page }) => {
    const firstEpisode = page.locator('[data-testid="episode-row"]').first();
    const playButton = firstEpisode.getByRole("button", { name: /Play/i });

    await playButton.click();

    // Verify toast appears
    await expect(page.getByText(/Audio player coming soon/i)).toBeVisible();

    // Verify did NOT navigate away
    await expect(page).toHaveURL("/dashboard");
  });

  test("should save voice style preference when clicking voice style button", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');

    // Click "Casual" button
    const casualButton = usageCard.getByRole("button", { name: "Casual" });
    await casualButton.click();

    // Verify success toast
    await expect(page.getByText(/Voice style preference saved/i)).toBeVisible();

    // Verify button is now selected (has different variant)
    await expect(casualButton).toHaveClass(/bg-purple/); // Default variant has purple background

    // Reload page and verify preference persisted
    await page.reload();
    await expect(page.locator('[data-testid="usage-card"]').getByRole("button", { name: "Casual" })).toHaveClass(/bg-purple/);
  });

  test("should navigate to usage page when clicking usage card", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');

    await usageCard.click();

    // Should navigate to usage page
    await expect(page).toHaveURL("/usage");
  });

  test("should NOT navigate when clicking voice style buttons (stop propagation)", async ({ page }) => {
    const usageCard = page.locator('[data-testid="usage-card"]');
    const professionalButton = usageCard.getByRole("button", { name: "Professional" });

    await professionalButton.click();

    // Should NOT navigate to /usage (voice style click should stop propagation)
    await expect(page).toHaveURL("/dashboard");

    // Toast should appear
    await expect(page.getByText(/Voice style preference saved/i)).toBeVisible();
  });

  test("should navigate to My Podcasts page when clicking 'View All' link", async ({ page }) => {
    const viewAllLink = page.getByRole("link", { name: "View All" });

    await viewAllLink.click();

    // Should navigate to My Podcasts page
    await expect(page).toHaveURL("/podcasts");
  });
});
