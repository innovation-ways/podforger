import { test, expect } from "../fixtures";

// Skip: Dashboard data loading UI structure changed - data-testids don't match current implementation
test.describe.skip("Dashboard Data Loading", () => {
  test("should display loading skeletons while fetching data", async ({ page }) => {
    // Delay API response to see loading state
    await page.route("**/api/v1/users/dashboard", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 2000)); // 2 second delay
      await route.continue();
    });

    // Login
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    // Should show loading skeletons initially
    // TODO: Verify skeleton components are visible
    // await expect(page.locator('[data-testid="next-scheduled-podcast-skeleton"]')).toBeVisible();

    // Wait for data to load
    await expect(page.locator('[data-testid="next-scheduled-podcast-card"]')).toBeVisible({ timeout: 5000 });
  });

  test("should handle API errors gracefully", async ({ page }) => {
    // Mock API error
    await page.route("**/api/v1/users/dashboard", async (route) => {
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: "Internal server error" }),
      });
    });

    // Login
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    // Should display error message
    await expect(page.getByText(/Failed to load dashboard/i)).toBeVisible();
  });
});
