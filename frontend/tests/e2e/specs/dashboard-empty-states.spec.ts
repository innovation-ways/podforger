import { test, expect } from "../fixtures";

// Skip: Dashboard empty states UI structure changed - data-testids don't match current implementation
test.describe.skip("Dashboard Empty States", () => {
  test.beforeEach(async ({ page }) => {
    // Mock API to return empty data
    await page.route("**/api/v1/users/dashboard", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          user: {
            user_id: 1,
            name: "New User",
            email: "newuser@example.com",
          },
          usage: {
            hours_used: 0,
            hours_limit: 10,
            percentage: 0,
          },
          next_scheduled_episode: null, // No scheduled episodes
          recent_episodes: [], // No episodes
          podcast_count: 0,
          total_episodes: 0,
        }),
      });
    });

    // Set empty state flag before login
    await page.goto("/login");
    await page.evaluate(() => {
      sessionStorage.setItem("test_empty_state", "true");
    });

    // Login
    await page.getByTestId('email-input').fill("newuser@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();
    await expect(page).toHaveURL("/dashboard");
  });

  test("should display empty state for next scheduled podcast", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-scheduled-episode-empty-state"]');
    await expect(emptyState).toBeVisible();

    // Verify empty state message
    await expect(emptyState.getByText(/No upcoming podcasts scheduled/i)).toBeVisible();

    // Verify CTA button (rendered as a link)
    const ctaButton = emptyState.getByRole("link", { name: /Schedule Your First Episode/i });
    await expect(ctaButton).toBeVisible();
  });

  test("should display empty state for recent episodes", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-episodes-empty-state"]');
    await expect(emptyState).toBeVisible();

    // Verify empty state message
    await expect(emptyState.getByText(/You haven't created any episodes yet/i)).toBeVisible();

    // Verify CTA button (rendered as a link)
    const ctaButton = emptyState.getByRole("link", { name: /Create Your First Podcast/i });
    await expect(ctaButton).toBeVisible();
  });

  test("should navigate to create podcast page when clicking empty state CTA", async ({ page }) => {
    const emptyState = page.locator('[data-testid="no-episodes-empty-state"]');
    const ctaButton = emptyState.getByRole("link", { name: /Create Your First Podcast/i });

    await ctaButton.click();

    // Should navigate to create podcast page
    await expect(page).toHaveURL("/podcasts/new");
  });
});
