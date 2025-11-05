import { test, expect } from "../fixtures";

test.describe("Settings Page", () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto("/login");
    await page.getByLabel("Email").fill("test@example.com");
    await page.getByLabel("Password").fill("password123");
    await page.getByRole("button", { name: /Log In/i }).click();

    // Wait for redirect to dashboard
    await expect(page).toHaveURL("/dashboard", { timeout: 10000 });

    // Navigate to settings
    await page.goto("/dashboard/settings");
  });

  test("should display settings page with user information", async ({ page }) => {
    await expect(page.locator('[data-testid="settings-page"]')).toBeVisible();

    // Verify page title
    await expect(page.getByRole("heading", { name: "Account Settings" })).toBeVisible();

    // Verify sections
    await expect(page.getByRole("heading", { name: "Account Information" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Change Password" })).toBeVisible();
  });

  test("should populate form with current user data", async ({ page }) => {
    const emailInput = page.locator('[data-testid="settings-email-input"]');

    // Email should be pre-filled
    await expect(emailInput).toHaveValue("test@example.com");
  });

  test("should update user email successfully", async ({ page }) => {
    const emailInput = page.locator('[data-testid="settings-email-input"]');
    const saveButton = page.locator('[data-testid="settings-save-button"]');

    // Change email
    await emailInput.clear();
    await emailInput.fill("newemail@example.com");

    // Save changes
    await saveButton.click();

    // Verify success toast
    await expect(page.getByText("Settings updated successfully")).toBeVisible({ timeout: 5000 });
  });

  test("should update user full name successfully", async ({ page }) => {
    const fullNameInput = page.locator('[data-testid="settings-fullname-input"]');
    const saveButton = page.locator('[data-testid="settings-save-button"]');

    // Change full name
    await fullNameInput.fill("John Doe");

    // Save changes
    await saveButton.click();

    // Verify success toast
    await expect(page.getByText("Settings updated successfully")).toBeVisible({ timeout: 5000 });
  });

  test("should validate password match before updating", async ({ page }) => {
    const passwordInput = page.locator('[data-testid="settings-password-input"]');
    const confirmPasswordInput = page.locator('[data-testid="settings-confirm-password-input"]');
    const saveButton = page.locator('[data-testid="settings-save-button"]');

    // Enter mismatching passwords
    await passwordInput.fill("NewPassword123!@#");
    await confirmPasswordInput.fill("DifferentPassword123!@#");

    // Try to save
    await saveButton.click();

    // Verify error toast
    await expect(page.getByText("Passwords do not match")).toBeVisible({ timeout: 5000 });
  });

  test("should show error for invalid password length", async ({ page }) => {
    const passwordInput = page.locator('[data-testid="settings-password-input"]');
    const confirmPasswordInput = page.locator('[data-testid="settings-confirm-password-input"]');
    const saveButton = page.locator('[data-testid="settings-save-button"]');

    // Enter short password
    await passwordInput.fill("Short1!");
    await confirmPasswordInput.fill("Short1!");

    // Try to save
    await saveButton.click();

    // Verify error toast (from API validation)
    await expect(page.getByText(/Password must be at least 12 characters/i)).toBeVisible({ timeout: 5000 });
  });

  test("should cancel changes and reset form", async ({ page }) => {
    const emailInput = page.locator('[data-testid="settings-email-input"]');
    const cancelButton = page.getByRole("button", { name: "Cancel" });

    // Change email
    await emailInput.clear();
    await emailInput.fill("changed@example.com");

    // Cancel changes
    await cancelButton.click();

    // Verify form is reset
    await expect(emailInput).toHaveValue("test@example.com");
    await expect(page.getByText("Changes discarded")).toBeVisible({ timeout: 5000 });
  });

  test("should display account status correctly", async ({ page }) => {
    // Verify account status is shown
    await expect(page.getByText(/Account Status:/)).toBeVisible();
    await expect(page.getByText("Active")).toBeVisible();

    // Verify account type is shown
    await expect(page.getByText(/Account Type:/)).toBeVisible();
    await expect(page.getByText("User")).toBeVisible();
  });

  test("should show info message when no changes are made", async ({ page }) => {
    const saveButton = page.locator('[data-testid="settings-save-button"]');

    // Try to save without making changes
    await saveButton.click();

    // Verify info toast
    await expect(page.getByText("No changes to save")).toBeVisible({ timeout: 5000 });
  });

  test("should be responsive on mobile viewport", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Verify page still renders correctly
    await expect(page.locator('[data-testid="settings-page"]')).toBeVisible();
    await expect(page.getByRole("heading", { name: "Account Settings" })).toBeVisible();
  });
});
