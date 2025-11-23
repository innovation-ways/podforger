import { test, expect } from "../fixtures";

test.describe("Settings Page", () => {
  test.beforeEach(async ({ page }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });

    // Login first
    await page.goto("/login");
    await page.getByTestId('email-input').fill("test@example.com");
    await page.getByTestId('password-input').fill("password123");
    await page.getByTestId('login-button').click();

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
    await expect(page.getByRole("heading", { name: "Security" })).toBeVisible();
  });

  test("should populate form with current user email", async ({ page }) => {
    const emailInput = page.locator('[data-testid="settings-email-input"]');

    // Wait for the email field to be populated (not just placeholder)
    // The fixture returns test@example.com for the logged-in user
    await expect(emailInput).toHaveValue("test@example.com", { timeout: 10000 });
  });

  test("should display first name and last name input fields", async ({ page }) => {
    const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
    const lastNameInput = page.locator('[data-testid="settings-lastname-input"]');

    // Check if fields are visible and editable
    await expect(firstNameInput).toBeVisible();
    await expect(lastNameInput).toBeVisible();
    await expect(firstNameInput).toBeEditable();
    await expect(lastNameInput).toBeEditable();
  });

  test("should open change password dialog", async ({ page }) => {
    // Click change password button
    await page.locator('[data-testid="change-password-btn"]').click();

    // Verify dialog is open - look for dialog role
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();

    // Verify dialog has password fields
    await expect(page.getByText(/change password/i).first()).toBeVisible();
  });

  test("should display account status correctly", async ({ page }) => {
    // Verify account status is shown
    await expect(page.getByText(/Account Status:/)).toBeVisible();
    await expect(page.getByText("Active")).toBeVisible();

    // Verify account type is shown
    await expect(page.getByText(/Account Type:/)).toBeVisible();
    await expect(page.getByText("User")).toBeVisible();
  });

  test("should be responsive on mobile viewport", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Verify page still renders correctly
    await expect(page.locator('[data-testid="settings-page"]')).toBeVisible();
    await expect(page.getByRole("heading", { name: "Account Settings" })).toBeVisible();
  });

  test("should display timezone with asterisk note", async ({ page }) => {
    // Verify timezone field has asterisk
    await expect(page.getByText("Timezone *")).toBeVisible();

    // Verify explanatory note
    await expect(page.getByText("* The Timezone is used when scheduling Podcast Episodes")).toBeVisible();
  });

  test("should display country selection dropdown", async ({ page }) => {
    const countrySelect = page.locator('[data-testid="settings-country-select"]');
    await expect(countrySelect).toBeVisible();
  });

  test("should display timezone selection dropdown", async ({ page }) => {
    const timezoneSelect = page.locator('[data-testid="settings-timezone-select"]');
    await expect(timezoneSelect).toBeVisible();
  });

  test("should display appearance theme selection", async ({ page }) => {
    // Verify appearance section exists
    await expect(page.getByRole("heading", { name: "Appearance" })).toBeVisible();

    // Verify theme buttons exist with correct testids
    await expect(page.locator('[data-testid="theme-light-button"]')).toBeVisible();
    await expect(page.locator('[data-testid="theme-dark-button"]')).toBeVisible();
    await expect(page.locator('[data-testid="theme-system-button"]')).toBeVisible();
  });

  test("should display save and cancel buttons", async ({ page }) => {
    const saveButton = page.locator('[data-testid="settings-save-button"]');
    const cancelButton = page.getByRole("button", { name: "Cancel" });

    await expect(saveButton).toBeVisible();
    await expect(cancelButton).toBeVisible();
  });

  test("should display profile picture section", async ({ page }) => {
    // Verify profile picture section exists
    await expect(page.getByRole("heading", { name: "Profile Picture" })).toBeVisible();

    // Verify Choose Photo button exists
    await expect(page.getByRole("button", { name: "Choose Photo" })).toBeVisible();
  });
});
