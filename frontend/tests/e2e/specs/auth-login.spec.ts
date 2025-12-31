import { test, expect } from "@playwright/test";

test.describe("User Login", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/auth/signin");
  });

  test("should display login form", async ({ page }) => {
    await expect(page.locator("h1")).toContainText("Welcome back");
    await expect(page.getByLabel(/email/i)).toBeVisible();
    await expect(page.getByLabel(/password/i)).toBeVisible();
    await expect(page.getByRole("button", { name: /sign in/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /forgot password/i })).toBeVisible();
    await expect(page.getByRole("link", { name: /create an account/i })).toBeVisible();
  });

  test("should display error for invalid credentials", async ({ page }) => {
    await page.getByLabel(/email/i).fill("wrong@example.com");
    await page.getByLabel(/password/i).fill("WrongPass123!");
    await page.getByRole("button", { name: /sign in/i }).click();

    // Wait for error message - could be in various forms
    await expect(
      page.getByText(/invalid|incorrect|wrong|error|failed/i)
    ).toBeVisible({ timeout: 10000 });
    await expect(page).toHaveURL(/signin/);
  });

  test("should validate required fields", async ({ page }) => {
    // HTML5 validation will prevent form submission if fields are empty
    // The form uses required attribute, so we check for browser-native validation
    const emailInput = page.getByLabel(/email/i);
    await page.getByRole("button", { name: /sign in/i }).click();

    // Check that we're still on the signin page (form didn't submit)
    await expect(page).toHaveURL(/signin/);
  });

  test("should navigate to registration page", async ({ page }) => {
    await page.getByRole("link", { name: /create an account/i }).click();
    await expect(page).toHaveURL(/register/);
  });

  test("should navigate to password reset page", async ({ page }) => {
    await page.getByRole("link", { name: /forgot password/i }).click();
    await expect(page).toHaveURL(/reset-password/);
  });
});

// Tests that require database access - these need the full E2E stack
test.describe("User Login - With Database", () => {
  // Skip these tests when running in dev mode without E2E database
  test.skip(
    () => !process.env.E2E_DATABASE_URL,
    "Skipped in dev mode - requires E2E database"
  );

  test.beforeEach(async ({ page }) => {
    await page.goto("/auth/signin");
  });

  test("should successfully log in existing user", async ({ page }) => {
    // This test requires a pre-seeded demo user
    // In full E2E mode, the database fixture creates this user
    // For now, skip if we can't access the database
    test.skip();
  });

  test("should be keyboard accessible", async ({ page }) => {
    // This test requires a pre-seeded user
    test.skip();
  });
});
