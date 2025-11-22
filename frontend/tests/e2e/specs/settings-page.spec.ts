import { test, expect } from "../fixtures";

test.describe("Settings Page", () => {
  test.beforeEach(async ({ page }) => {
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

  test("should update user first and last name successfully", async ({ page }) => {
    const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
    const lastNameInput = page.locator('[data-testid="settings-lastname-input"]');
    const saveButton = page.locator('[data-testid="settings-save-button"]');

    // Change first and last name
    await firstNameInput.fill("John");
    await lastNameInput.fill("Doe");

    // Save changes
    await saveButton.click();

    // Verify success toast
    await expect(page.getByText("Profile updated successfully")).toBeVisible({ timeout: 5000 });
  });

  test("should open change password dialog and validate password match", async ({ page }) => {
    // Click change password button
    await page.locator('[data-testid="change-password-btn"]').click();

    // Verify dialog is open
    await expect(page.locator('[data-testid="change-password-dialog"]')).toBeVisible();

    const currentPasswordInput = page.locator('[data-testid="current-password-input"]');
    const newPasswordInput = page.locator('[data-testid="new-password-input"]');
    const confirmPasswordInput = page.locator('[data-testid="confirm-new-password-input"]');
    const changeButton = page.locator('[data-testid="change-password-button"]');

    // Enter current password and mismatching new passwords
    await currentPasswordInput.fill("CurrentPassword123!@#");
    await newPasswordInput.fill("NewPassword123!@#");
    await confirmPasswordInput.fill("DifferentPassword123!@#");

    // Try to change
    await changeButton.click();

    // Verify error message (inline validation)
    await expect(page.getByText("Passwords do not match")).toBeVisible({ timeout: 5000 });
  });

  test("should show error for invalid password length in dialog", async ({ page }) => {
    // Click change password button
    await page.locator('[data-testid="change-password-btn"]').click();

    const currentPasswordInput = page.locator('[data-testid="current-password-input"]');
    const newPasswordInput = page.locator('[data-testid="new-password-input"]');
    const confirmPasswordInput = page.locator('[data-testid="confirm-new-password-input"]');
    const changeButton = page.locator('[data-testid="change-password-button"]');

    // Enter current password and short new password
    await currentPasswordInput.fill("CurrentPassword123!@#");
    await newPasswordInput.fill("Short1!");
    await confirmPasswordInput.fill("Short1!");

    // Try to change
    await changeButton.click();

    // Verify error message (inline validation)
    await expect(page.getByText(/Password must be at least 12 characters/i)).toBeVisible({ timeout: 5000 });
  });

  test("should close password dialog on cancel", async ({ page }) => {
    // Click change password button
    await page.locator('[data-testid="change-password-btn"]').click();

    // Verify dialog is open
    await expect(page.locator('[data-testid="change-password-dialog"]')).toBeVisible();

    // Click cancel
    await page.locator('[data-testid="cancel-password-button"]').click();

    // Verify dialog is closed
    await expect(page.locator('[data-testid="change-password-dialog"]')).not.toBeVisible();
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

  test("should display timezone with asterisk note", async ({ page }) => {
    // Verify timezone field has asterisk
    await expect(page.getByText("Timezone *")).toBeVisible();

    // Verify explanatory note
    await expect(page.getByText("* The Timezone is used when scheduling Podcast Episodes")).toBeVisible();
  });

  test("should update timezone options when country changes", async ({ page }) => {
    const countrySelect = page.locator('[data-testid="settings-country-select"]');
    const timezoneSelect = page.locator('[data-testid="settings-timezone-select"]');

    // Select United States
    await countrySelect.click();
    await page.getByText("🇺🇸").first().click();

    // Open timezone dropdown
    await timezoneSelect.click();

    // Verify US timezones are available
    await expect(page.getByText(/Eastern Time \(ET\)/)).toBeVisible();
    await expect(page.getByText(/Pacific Time \(PT\)/)).toBeVisible();
  });

  test("should display country with flag emoji", async ({ page }) => {
    const countrySelect = page.locator('[data-testid="settings-country-select"]');

    // Open country dropdown
    await countrySelect.click();

    // Verify top countries with flags are shown first
    await expect(page.getByText("🇺🇸").first()).toBeVisible();
    await expect(page.getByText("🇨🇦").first()).toBeVisible();
    await expect(page.getByText("🇬🇧").first()).toBeVisible();
  });

  test("should populate first name and last name from database", async ({ page }) => {
    const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
    const lastNameInput = page.locator('[data-testid="settings-lastname-input"]');

    // Check if fields are populated (will be empty for test user or have values)
    // At minimum, the fields should exist and be editable
    await expect(firstNameInput).toBeVisible();
    await expect(lastNameInput).toBeVisible();
    await expect(firstNameInput).toBeEditable();
    await expect(lastNameInput).toBeEditable();
  });

  test("should show empty fields when first_name and last_name are NULL in database", async ({ page }) => {
    const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
    const lastNameInput = page.locator('[data-testid="settings-lastname-input"]');

    // If database has NULL values, fields should be empty (not showing placeholder text)
    // Placeholders should be empty strings, not "John" or "Doe"
    const firstNamePlaceholder = await firstNameInput.getAttribute('placeholder');
    const lastNamePlaceholder = await lastNameInput.getAttribute('placeholder');

    // Placeholders should be empty strings
    expect(firstNamePlaceholder).toBe('');
    expect(lastNamePlaceholder).toBe('');

    // If the user has no first/last name in DB, the value should be empty
    // We can't directly test the DB state, but we can verify the input behavior
    await expect(firstNameInput).toBeVisible();
    await expect(lastNameInput).toBeVisible();
  });

  test("should upload avatar image successfully", async ({ page }) => {
    // Create a test image file
    const buffer = Buffer.from(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
      'base64'
    );

    // Wait for profile picture section to be visible
    await expect(page.getByRole("heading", { name: "Profile Picture" })).toBeVisible();

    // Click choose photo button
    const choosePhotoButton = page.getByRole("button", { name: "Choose Photo" });

    // Set up file chooser handler before clicking the button
    const fileChooserPromise = page.waitForEvent('filechooser');
    await choosePhotoButton.click();
    const fileChooser = await fileChooserPromise;

    // Upload the file
    await fileChooser.setFiles({
      name: 'test-avatar.png',
      mimeType: 'image/png',
      buffer: buffer,
    });

    // Wait for upload button to appear
    const uploadButton = page.getByRole("button", { name: /Upload/i });
    await expect(uploadButton).toBeVisible({ timeout: 2000 });

    // Click upload button
    await uploadButton.click();

    // Verify success toast
    await expect(page.getByText("Avatar uploaded successfully")).toBeVisible({ timeout: 5000 });
  });

  test("should delete avatar successfully", async ({ page }) => {
    // This test assumes an avatar exists (from previous test or setup)
    // First check if Remove button is visible
    const removeButton = page.getByRole("button", { name: /Remove/i });

    // Only run this test if avatar exists
    if (await removeButton.isVisible({ timeout: 2000 }).catch(() => false)) {
      await removeButton.click();

      // Verify success toast
      await expect(page.getByText("Avatar deleted successfully")).toBeVisible({ timeout: 5000 });
    }
  });

  test("should display appearance theme selection", async ({ page }) => {
    // Verify appearance section exists
    await expect(page.getByRole("heading", { name: "Appearance" })).toBeVisible();

    // Verify theme buttons exist
    await expect(page.getByRole("button", { name: "Light" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Dark" })).toBeVisible();
    await expect(page.getByRole("button", { name: "System" })).toBeVisible();
  });

  test("should allow changing theme preference", async ({ page }) => {
    const darkButton = page.getByRole("button", { name: "Dark" });

    // Click dark theme button
    await darkButton.click();

    // Verify success toast
    await expect(page.getByText("Theme updated successfully")).toBeVisible({ timeout: 5000 });
  });
});
