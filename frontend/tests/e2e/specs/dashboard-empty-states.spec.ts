import { test, expect } from "../fixtures";

test.describe("Dashboard Empty States", () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create a new user with no podcasts/schedules
    const email = `empty-state-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
    await page.goto("/dashboard");
    await page.waitForLoadState('load');
  });

  test("should display empty state for next scheduled podcast", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-scheduled-episode-empty-state"]');
    await expect(emptyState).toBeVisible({ timeout: 10000 });

    // Verify empty state message (updated to match current implementation)
    await expect(emptyState.getByText(/No podcasts scheduled/i)).toBeVisible();

    // Verify CTA button
    const ctaButton = emptyState.getByRole("button", { name: /Create Schedule/i });
    await expect(ctaButton).toBeVisible();
  });

  test("should display empty state for recent episodes", async ({ page }) => {
    // For a new user with no podcasts, the testid is different
    const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"]');
    await expect(emptyState).toBeVisible({ timeout: 10000 });

    // Verify empty state message (updated to match current implementation)
    await expect(emptyState.getByText(/You haven't created any podcasts yet/i)).toBeVisible();

    // Verify CTA button (rendered as a link inside Button component)
    const ctaLink = emptyState.getByRole("link", { name: /Create Your First Podcast/i });
    await expect(ctaLink).toBeVisible();
  });

  test("should navigate to create podcast page when clicking empty state CTA", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-episodes-empty-state-no-podcasts"]');
    const ctaLink = emptyState.getByRole("link", { name: /Create Your First Podcast/i });

    await ctaLink.click();

    // Should navigate to create podcast page (correct route is /dashboard/podcasts/new)
    await expect(page).toHaveURL(/\/dashboard\/podcasts\/new|\/podcasts\/new/);
  });
});
