import { test, expect, createTestUser } from "../fixtures";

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

test.describe("User Login - With Database", () => {
  test("should successfully log in existing user", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create a test user
    const { email, password } = await createTestUser(db);

    // Navigate to signin
    await page.goto("/auth/signin");

    // Fill credentials
    await page.getByLabel(/email/i).fill(email);
    await page.getByLabel(/password/i).fill(password);
    await page.getByRole("button", { name: /sign in/i }).click();

    // Should redirect to dashboard
    await expect(page).toHaveURL(/dashboard/, { timeout: 15000 });
    await expect(page.locator("h1")).toContainText("Hello,");
  });

  test("should be keyboard accessible", async ({ page, db, setupMocks }) => {
    await setupMocks();

    // Create a test user
    const { email, password } = await createTestUser(db);

    // Navigate to signin
    await page.goto("/auth/signin");

    // Focus email field and type using keyboard
    const emailInput = page.getByLabel(/email/i);
    await emailInput.focus();
    await page.keyboard.type(email);

    // Tab order is: Email → "Forgot password?" link → Password → Submit
    // So we need to Tab twice to reach password field
    await page.keyboard.press("Tab"); // Skip "Forgot password?" link
    await page.keyboard.press("Tab"); // Now on password field
    await page.keyboard.type(password);

    // Tab to submit button and press Enter
    await page.keyboard.press("Tab");
    await page.keyboard.press("Enter");

    // Should redirect to dashboard
    await expect(page).toHaveURL(/dashboard/, { timeout: 15000 });
  });
});
