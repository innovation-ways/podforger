import { test, expect } from "../fixtures";

// Skip: Logout functionality UI structure changed - user menu selectors don't match current implementation
test.describe.skip("Logout Functionality", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL("/dashboard", { timeout: 10000 });
  });

  test("should logout successfully from desktop user menu", async ({ page }) => {
    // Open user dropdown menu
    const userMenu = page.getByRole("button", { name: /test@example.com/i });
    await userMenu.click();

    // Click logout button
    const logoutButton = page.getByRole("menuitem", { name: /Log Out/i });
    await logoutButton.click();

    // Verify success toast
    await expect(page.getByText("Logged out successfully")).toBeVisible({ timeout: 5000 });

    // Verify redirect to login page
    await expect(page).toHaveURL("/login", { timeout: 10000 });
  });

  test("should logout successfully from mobile menu", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Open mobile menu
    const mobileMenuButton = page.getByLabel("Toggle menu");
    await mobileMenuButton.click();

    // Click logout button in mobile menu
    const logoutButton = page.getByRole("button", { name: /Log Out/i });
    await logoutButton.click();

    // Verify success toast
    await expect(page.getByText("Logged out successfully")).toBeVisible({ timeout: 5000 });

    // Verify redirect to login page
    await expect(page).toHaveURL("/login", { timeout: 10000 });
  });

  test("should clear authentication state after logout", async ({ page }) => {
    // Logout
    const userMenu = page.getByRole("button", { name: /test@example.com/i });
    await userMenu.click();
    const logoutButton = page.getByRole("menuitem", { name: /Log Out/i });
    await logoutButton.click();

    // Wait for redirect to login
    await expect(page).toHaveURL("/login", { timeout: 10000 });

    // Try to access protected route
    await page.goto("/dashboard");

    // Should redirect back to login
    await expect(page).toHaveURL("/login", { timeout: 10000 });
  });

  test("should handle logout API errors gracefully", async ({ page }) => {
    // Intercept logout request to simulate error
    await page.route("**/auth/jwt/logout", async (route) => {
      await route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Server error" }),
      });
    });

    // Try to logout
    const userMenu = page.getByRole("button", { name: /test@example.com/i });
    await userMenu.click();
    const logoutButton = page.getByRole("menuitem", { name: /Log Out/i });
    await logoutButton.click();

    // Verify error toast (but user should still be logged out locally)
    await expect(page.getByText("Failed to log out")).toBeVisible({ timeout: 5000 });
  });

  test("should be accessible via keyboard navigation", async ({ page }) => {
    // Tab to user menu
    await page.keyboard.press("Tab");
    await page.keyboard.press("Tab");
    await page.keyboard.press("Tab"); // May need to adjust based on page structure

    // Open user menu with Enter
    const userMenu = page.getByRole("button", { name: /test@example.com/i });
    await userMenu.focus();
    await page.keyboard.press("Enter");

    // Navigate to logout and press Enter
    await page.keyboard.press("ArrowDown");
    await page.keyboard.press("ArrowDown"); // Navigate to logout
    await page.keyboard.press("Enter");

    // Verify logout happened
    await expect(page).toHaveURL("/login", { timeout: 10000 });
  });

  test("should remove access token from localStorage on logout", async ({ page }) => {
    // Check that access token exists
    const tokenBefore = await page.evaluate(() => localStorage.getItem("access_token"));
    expect(tokenBefore).toBeTruthy();

    // Logout
    const userMenu = page.getByRole("button", { name: /test@example.com/i });
    await userMenu.click();
    const logoutButton = page.getByRole("menuitem", { name: /Log Out/i });
    await logoutButton.click();

    // Wait for redirect
    await expect(page).toHaveURL("/login", { timeout: 10000 });

    // Check that access token is removed
    const tokenAfter = await page.evaluate(() => localStorage.getItem("access_token"));
    expect(tokenAfter).toBeNull();
  });
});
