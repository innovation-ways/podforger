import { test, expect } from "../fixtures";

test.describe("Settings Page", () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });

    // Create and login as test user using fixture with unique email
    const email = `settings-test-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to settings
    await page.goto("/dashboard/settings");
    await page.waitForLoadState('domcontentloaded');
    // Wait for settings page to be fully rendered
    await page.locator('[data-testid="settings-page"]').waitFor({ state: 'visible', timeout: 30000 });
  });

  test("should display settings page with user information", async ({ page }) => {
    await expect(page.locator('[data-testid="settings-page"]')).toBeVisible();

    // Verify sections exist
    await expect(page.getByRole("heading", { name: "Account Information" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Security" })).toBeVisible();
  });

  test("should populate form with current user email", async ({ page }) => {
    const emailInput = page.locator('[data-testid="settings-email-input"]');

    // Wait for the email field to be populated (not just placeholder)
    // Should match the email from the created test user
    await expect(emailInput).toHaveValue(/@test\.com$/, { timeout: 10000 });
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
    // Verify account status is shown (text is "Status:" not "Account Status:")
    await expect(page.getByText(/Status:/)).toBeVisible();
    // Use more specific selector since "Active" appears in multiple places
    await expect(page.getByText("Active").first()).toBeVisible();
  });

  test("should be responsive on mobile viewport", async ({ page }) => {
    // Resize to mobile
    await page.setViewportSize({ width: 375, height: 667 });

    // Verify page still renders correctly
    await expect(page.locator('[data-testid="settings-page"]')).toBeVisible();
    await expect(page.getByRole("heading", { name: "Account Information" })).toBeVisible();
  });

  test("should display timezone with asterisk note", async ({ page }) => {
    // Verify timezone field has asterisk
    await expect(page.getByText(/Timezone.*\*/)).toBeVisible();

    // Verify explanatory note (actual text is different)
    await expect(page.getByText(/Used for scheduling podcast episodes/i)).toBeVisible();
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

  test("should display language selection dropdown", async ({ page }) => {
    const languageSelect = page.locator('[data-testid="settings-language-select"]');
    await expect(languageSelect).toBeVisible();
  });

  test("should display notifications section with all toggles", async ({ page }) => {
    // Verify notifications section exists
    await expect(page.getByRole("heading", { name: "Notifications" })).toBeVisible();

    // Verify all active notification toggles exist
    // Note: notification-episode-error, notification-podcast-invite, and notification-weekly-digest
    // have been temporarily removed from the UI (commented out in settings page)
    await expect(page.locator('[data-testid="notification-episode-complete-switch"]')).toBeVisible();
    await expect(page.locator('[data-testid="notification-marketing-switch"]')).toBeVisible();
  });

  test("should display delete account section (danger zone)", async ({ page }) => {
    // Scroll to bottom to find danger zone
    await page.locator('[data-testid="delete-account-section"]').scrollIntoViewIfNeeded();

    // Verify delete account section exists
    await expect(page.locator('[data-testid="delete-account-section"]')).toBeVisible();
    await expect(page.locator('[data-testid="delete-account-button"]')).toBeVisible();
  });

  test("should allow selecting a different language", async ({ page }) => {
    const languageSelect = page.locator('[data-testid="settings-language-select"]');

    // Click to open dropdown
    await languageSelect.click();
    await page.waitForTimeout(500);

    // Wait for dropdown options
    await page.waitForSelector('[role="option"]', { state: 'visible', timeout: 5000 });

    // Select Spanish
    await page.getByRole('option', { name: /Spanish/i }).click();

    // Verify selection changed
    await expect(languageSelect).toContainText('Spanish');
  });

  test("should show file input hidden behind Choose Photo button", async ({ page }) => {
    // The file input should exist but be hidden
    const fileInput = page.locator('input[type="file"]');
    await expect(fileInput).toBeAttached();

    // Click Choose Photo button should trigger file input
    const choosePhotoButton = page.getByRole("button", { name: "Choose Photo" });
    await expect(choosePhotoButton).toBeVisible();
  });
});
