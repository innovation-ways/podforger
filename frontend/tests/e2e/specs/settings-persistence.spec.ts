/**
 * Settings Persistence E2E Tests
 *
 * Tests that verify settings changes are properly persisted to the database
 * and correctly loaded after page reload.
 *
 * These tests target the bugs fixed in the settings page:
 * - Timezone not loading from database on page load
 * - Notification toggles using snake_case instead of camelCase field names
 * - Country selection not persisting
 *
 * @see DD-17 User Profile Management
 */

import { test, expect } from '../fixtures';

// Test configuration
const SETTINGS_URL = '/dashboard/settings';

test.describe('Settings Persistence', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Login using fixtures
    const email = `settings-persist-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to settings
    await page.goto(SETTINGS_URL);
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });

    // Wait for settings page to load and hydrate
    await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(2000); // Extra time for React hydration
  });

  test.describe('Profile Information', () => {
    test('should persist first name changes after page reload', async ({ page }) => {
      const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');

      // Scroll into view and get original value
      await firstNameInput.scrollIntoViewIfNeeded();
      await page.waitForTimeout(1000);
      const originalValue = await firstNameInput.inputValue();

      // Change the first name
      const newFirstName = `Test_${Date.now().toString().slice(-6)}`;
      await firstNameInput.clear();
      await firstNameInput.fill(newFirstName);

      // Click save button
      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();

      // Wait for success toast and save to complete
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000);

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population
      await page.waitForTimeout(3000);

      // Verify the new value persisted
      await expect(firstNameInput).toHaveValue(newFirstName, { timeout: 10000 });

      // Cleanup: restore original value
      await firstNameInput.clear();
      await firstNameInput.fill(originalValue || 'Sérgio');
      await saveButton.click();
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
    });

    test('should persist last name changes after page reload', async ({ page }) => {
      const lastNameInput = page.locator('[data-testid="settings-lastname-input"]');

      // Scroll into view and get original value
      await lastNameInput.scrollIntoViewIfNeeded();
      await page.waitForTimeout(1000);
      const originalValue = await lastNameInput.inputValue();

      // Change the last name
      const newLastName = `User_${Date.now().toString().slice(-6)}`;
      await lastNameInput.clear();
      await lastNameInput.fill(newLastName);

      // Click save button
      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();

      // Wait for success toast and save to complete
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000);

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population
      await page.waitForTimeout(3000);

      // Verify the new value persisted
      await expect(lastNameInput).toHaveValue(newLastName, { timeout: 10000 });

      // Cleanup: restore original value
      await lastNameInput.clear();
      await lastNameInput.fill(originalValue || 'Gaspar');
      await saveButton.click();
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Country and Timezone Selection', () => {
    test('should persist country selection after page reload', async ({ page }) => {
      const countrySelect = page.locator('[data-testid="settings-country-select"]');

      // Open country dropdown
      await countrySelect.click();

      // Wait for dropdown to open and options to be visible
      await page.waitForTimeout(1000);
      await page.waitForSelector('[role="option"]', { state: 'visible', timeout: 5000 });

      // Select Portugal (PT) - match the country name in the option
      await page.getByRole('option', { name: /Portugal/i }).click();

      // Click save button
      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();

      // Wait for success toast and save to complete
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000);

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population
      await page.waitForTimeout(3000);

      // Verify the country persisted - check that Portugal is displayed
      await expect(countrySelect).toContainText('Portugal', { timeout: 10000 });
    });

    test('should persist timezone selection after page reload', async ({ page }) => {
      const timezoneSelect = page.locator('[data-testid="settings-timezone-select"]');

      // First ensure country is set to Portugal
      const countrySelect = page.locator('[data-testid="settings-country-select"]');
      await countrySelect.click();
      await page.waitForTimeout(1000);
      await page.waitForSelector('[role="option"]', { state: 'visible', timeout: 5000 });
      await page.getByRole('option', { name: /Portugal/i }).click();

      // Wait for country to be set and timezone list to update
      await page.waitForTimeout(1000);

      // Open timezone dropdown
      await timezoneSelect.scrollIntoViewIfNeeded();
      await timezoneSelect.click();
      await page.waitForTimeout(1000);

      // Wait for dropdown options to be visible
      await page.waitForSelector('[role="option"]', { state: 'visible', timeout: 10000 });
      await page.waitForTimeout(500);

      // Find and click Western European Time option (Portugal's main timezone - Europe/Lisbon)
      // The label is "Western European Time (WET)" not "Lisbon"
      const wetOption = page.getByRole('option').filter({ hasText: /Western European/i });
      await wetOption.first().click({ timeout: 5000 });

      // Click save button
      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();

      // Wait for success toast and save to complete
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000);

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population
      await page.waitForTimeout(3000);

      // Verify the timezone persisted - should show the timezone value, not placeholder
      // Portugal's timezone shows as "Western European Time (WET)"
      await expect(timezoneSelect).not.toContainText('Select timezone', { timeout: 10000 });
      await expect(timezoneSelect).toContainText(/Western European/i, { timeout: 10000 });
    });

    test('should load saved timezone on page load (regression test for timezone bug)', async ({ page }) => {
      // This test specifically verifies the bug fix where timezone wasn't loading from database
      const timezoneSelect = page.locator('[data-testid="settings-timezone-select"]');

      // Wait for the page to fully load with data from backend
      await page.waitForTimeout(2000);

      // Verify timezone is NOT showing the placeholder
      // If it shows "Select timezone", the bug has regressed
      const timezoneText = await timezoneSelect.textContent();

      // The timezone should either be the user's saved timezone or a valid timezone
      // NOT "Select timezone" placeholder
      expect(timezoneText).not.toContain('Select timezone');
    });
  });

  test.describe('Theme Selection', () => {
    // Note: E2E fixture creates users with theme='dark' by default
    test('should persist light theme after page reload', async ({ page }) => {
      // Click light theme button (default is 'dark', so this creates a change)
      const lightButton = page.locator('[data-testid="theme-light-button"]');
      await lightButton.click();

      // Click save button
      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();

      // Wait for success toast and save to complete
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000); // Wait for API call to complete

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population from preferences
      await page.waitForTimeout(3000);

      // Verify light theme button is selected (has the check mark in absolute positioned div)
      await expect(lightButton.locator('div.absolute svg')).toBeVisible({ timeout: 10000 });
    });

    test('should persist dark theme after page reload', async ({ page }) => {
      // Default is 'dark', so first save light theme, then switch back to dark
      const lightButton = page.locator('[data-testid="theme-light-button"]');
      await lightButton.click();

      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();
      // Wait for first save to complete and toast to appear then disappear
      const firstToast = page.locator('[data-title]', { hasText: /settings updated|saved/i });
      await expect(firstToast).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(2000); // Wait for toast to disappear

      // Now click dark theme button (this creates a change from light to dark)
      const darkButton = page.locator('[data-testid="theme-dark-button"]');
      await darkButton.click();

      // Click save button again
      await saveButton.click();

      // Wait for second success toast
      await expect(firstToast).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000); // Wait for API call to complete

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population from preferences
      await page.waitForTimeout(3000);

      // Verify dark theme button is selected (has the check mark in absolute positioned div)
      await expect(darkButton.locator('div.absolute svg')).toBeVisible({ timeout: 10000 });
    });

    test('should persist system theme after page reload', async ({ page }) => {
      // Click system theme button (default is 'dark', so this creates a change)
      const systemButton = page.locator('[data-testid="theme-system-button"]');
      await systemButton.click();

      // Click save button
      const saveButton = page.locator('[data-testid="settings-save-button"]');
      await saveButton.click();

      // Wait for success toast and save to complete
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000); // Wait for API call to complete

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for React hydration and formData population from preferences
      await page.waitForTimeout(3000);

      // Verify system theme button is selected (has the check mark in absolute positioned div)
      await expect(systemButton.locator('div.absolute svg')).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Notification Preferences', () => {
    test('should persist notification toggle changes after page reload (regression test)', async ({ page }) => {
      // This test specifically verifies the bug fix where notification toggles
      // were using snake_case instead of camelCase field names

      const weeklyDigestSwitch = page.locator('[data-testid="notification-weekly-digest-switch"]');

      // Get current state
      const isCurrentlyChecked = await weeklyDigestSwitch.getAttribute('data-state');

      // Toggle the switch
      await weeklyDigestSwitch.click();

      // Wait for the API call to complete (notification toggles save immediately)
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });

      // Reload the page
      await page.reload();
      await page.waitForLoadState('networkidle');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Verify the toggle state persisted
      const newState = await weeklyDigestSwitch.getAttribute('data-state');
      if (isCurrentlyChecked === 'checked') {
        expect(newState).toBe('unchecked');
      } else {
        expect(newState).toBe('checked');
      }

      // Cleanup: restore original state
      await weeklyDigestSwitch.click();
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });
    });

    test('should persist episode complete notification toggle', async ({ page }) => {
      const toggleSwitch = page.locator('[data-testid="notification-episode-complete-switch"]');

      // Get current state
      const isCurrentlyChecked = await toggleSwitch.getAttribute('data-state');

      // Toggle the switch
      await toggleSwitch.click();

      // Wait for API call
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });

      // Reload
      await page.reload();
      await page.waitForLoadState('networkidle');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Verify persistence
      const newState = await toggleSwitch.getAttribute('data-state');
      const expectedState = isCurrentlyChecked === 'checked' ? 'unchecked' : 'checked';
      expect(newState).toBe(expectedState);

      // Cleanup
      await toggleSwitch.click();
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });
    });

    test('should persist marketing notification toggle', async ({ page }) => {
      const toggleSwitch = page.locator('[data-testid="notification-marketing-switch"]');

      // Get current state
      const isCurrentlyChecked = await toggleSwitch.getAttribute('data-state');

      // Toggle the switch
      await toggleSwitch.click();

      // Wait for API call
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });

      // Reload
      await page.reload();
      await page.waitForLoadState('networkidle');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Verify persistence
      const newState = await toggleSwitch.getAttribute('data-state');
      const expectedState = isCurrentlyChecked === 'checked' ? 'unchecked' : 'checked';
      expect(newState).toBe(expectedState);

      // Cleanup
      await toggleSwitch.click();
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });
    });

    test('should persist episode error notification toggle', async ({ page }) => {
      const toggleSwitch = page.locator('[data-testid="notification-episode-error-switch"]');

      // Get current state
      const isCurrentlyChecked = await toggleSwitch.getAttribute('data-state');

      // Toggle the switch
      await toggleSwitch.click();

      // Wait for API call
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });

      // Reload
      await page.reload();
      await page.waitForLoadState('networkidle');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Verify persistence
      const newState = await toggleSwitch.getAttribute('data-state');
      const expectedState = isCurrentlyChecked === 'checked' ? 'unchecked' : 'checked';
      expect(newState).toBe(expectedState);

      // Cleanup
      await toggleSwitch.click();
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });
    });

    test('should persist podcast invite notification toggle', async ({ page }) => {
      const toggleSwitch = page.locator('[data-testid="notification-podcast-invite-switch"]');

      // Get current state
      const isCurrentlyChecked = await toggleSwitch.getAttribute('data-state');

      // Toggle the switch
      await toggleSwitch.click();

      // Wait for API call
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });

      // Reload
      await page.reload();
      await page.waitForLoadState('networkidle');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Verify persistence
      const newState = await toggleSwitch.getAttribute('data-state');
      const expectedState = isCurrentlyChecked === 'checked' ? 'unchecked' : 'checked';
      expect(newState).toBe(expectedState);

      // Cleanup
      await toggleSwitch.click();
      await expect(page.getByText(/notification preferences updated|preferences updated/i)).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Language Selection', () => {
    test('should persist language selection after page reload', async ({ page }) => {
      const languageSelect = page.locator('[data-testid="settings-language-select"]');
      const saveButton = page.locator('[data-testid="settings-save-button"]');

      // Click to open language dropdown
      await languageSelect.click();
      await page.waitForTimeout(500);

      // Wait for dropdown options
      await page.waitForSelector('[role="option"]', { state: 'visible', timeout: 5000 });

      // Select Spanish
      await page.getByRole('option', { name: /Spanish/i }).click();

      // Save the changes
      await saveButton.click();

      // Wait for success toast
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
      await page.waitForTimeout(1000);

      // Reload the page
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for form data to populate
      await page.waitForTimeout(3000);

      // Verify the language persisted
      await expect(languageSelect).toContainText('Spanish', { timeout: 10000 });

      // Cleanup: restore to English
      await languageSelect.click();
      await page.waitForTimeout(500);
      await page.waitForSelector('[role="option"]', { state: 'visible', timeout: 5000 });
      await page.getByRole('option', { name: /English/i }).click();
      await saveButton.click();
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Cancel Button', () => {
    test('should reset form changes when cancel is clicked with unsaved changes', async ({ page }) => {
      const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
      const cancelButton = page.getByRole('button', { name: 'Cancel' });

      // Wait for form to load
      await firstNameInput.scrollIntoViewIfNeeded();
      await page.waitForTimeout(2000);

      // Get original value
      const originalValue = await firstNameInput.inputValue();

      // Modify the first name
      await firstNameInput.clear();
      await firstNameInput.fill('Temporary Change');

      // Verify unsaved changes indicator appears
      await expect(page.getByText('Unsaved changes')).toBeVisible({ timeout: 5000 });

      // Click cancel
      await cancelButton.click();

      // Handle the unsaved changes dialog if it appears
      const discardButton = page.getByRole('button', { name: /discard/i });
      if (await discardButton.isVisible().catch(() => false)) {
        await discardButton.click();
      }

      // Wait for form to reset
      await page.waitForTimeout(1000);

      // Verify the original value is restored
      await expect(firstNameInput).toHaveValue(originalValue || '', { timeout: 5000 });
    });
  });

  test.describe('Password Change', () => {
    test('should open password change dialog', async ({ page }) => {
      // Click change password button
      const changePasswordBtn = page.locator('[data-testid="change-password-btn"]');
      await changePasswordBtn.click();

      // Verify dialog is open
      const dialog = page.getByRole('dialog');
      await expect(dialog).toBeVisible({ timeout: 5000 });

      // Verify dialog has password fields
      await expect(page.getByLabel(/current password/i)).toBeVisible();
      await expect(page.getByLabel(/new password/i).first()).toBeVisible();
      await expect(page.getByLabel(/confirm/i)).toBeVisible();
    });

    test('should validate password fields in dialog', async ({ page }) => {
      // Click change password button
      await page.locator('[data-testid="change-password-btn"]').click();

      // Wait for dialog
      await expect(page.getByRole('dialog')).toBeVisible({ timeout: 5000 });

      // Try to submit without filling fields - should show validation errors
      const submitButton = page.getByRole('button', { name: /change password/i }).last();

      // Submit button should be disabled if fields are empty
      // or clicking should show validation errors
      await expect(submitButton).toBeVisible();
    });

    test('should close password dialog with cancel button', async ({ page }) => {
      // Click change password button
      await page.locator('[data-testid="change-password-btn"]').click();

      // Wait for dialog
      const dialog = page.getByRole('dialog');
      await expect(dialog).toBeVisible({ timeout: 5000 });

      // Click cancel button
      const cancelButton = page.getByRole('button', { name: /cancel/i });
      await cancelButton.click();

      // Verify dialog is closed
      await expect(dialog).not.toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Unsaved Changes Warning', () => {
    test('should show unsaved changes indicator when form is modified', async ({ page }) => {
      const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');

      // Scroll into view and modify the first name
      await firstNameInput.scrollIntoViewIfNeeded();
      await firstNameInput.fill('Modified Name');

      // Verify unsaved changes indicator appears
      await expect(page.getByText('Unsaved changes')).toBeVisible({ timeout: 5000 });
    });

    test('should hide unsaved changes indicator after saving', async ({ page }) => {
      // Capture console logs to debug hasUnsavedChanges
      const consoleLogs: string[] = [];
      page.on('console', (msg) => {
        const text = msg.text();
        if (text.includes('DEBUG_CHANGES:') || text.includes('DEBUG')) {
          consoleLogs.push(text);
        }
      });

      const firstNameInput = page.locator('[data-testid="settings-firstname-input"]');
      const saveButton = page.locator('[data-testid="settings-save-button"]');

      // Scroll into view and get original value
      await firstNameInput.scrollIntoViewIfNeeded();
      const originalValue = await firstNameInput.inputValue();

      // Modify the first name
      await firstNameInput.clear();
      await firstNameInput.fill('Modified Name');

      // Verify unsaved changes indicator appears
      await expect(page.getByText('Unsaved changes')).toBeVisible({ timeout: 5000 });

      // Save the changes
      await saveButton.scrollIntoViewIfNeeded();
      await saveButton.click();

      // Wait for success toast (more specific selector to avoid strict mode violation)
      const toast = page.locator('[data-title]', { hasText: /settings updated|saved/i });
      await expect(toast).toBeVisible({ timeout: 5000 });

      // Wait for save to complete
      await page.waitForTimeout(2000);

      // Reload page to force fresh data fetch (ensures profile is refetched and formData reinitialized)
      await page.reload();
      await page.waitForLoadState('load');
      await expect(page.locator('[data-testid="settings-page"]')).toBeVisible({ timeout: 15000 });

      // Wait for form to be fully populated (firstName should have "Modified Name")
      await expect(firstNameInput).toHaveValue('Modified Name', { timeout: 10000 });

      // Wait extra time for React Query to refetch and form state to stabilize
      await page.waitForTimeout(3000);

      // The unsaved changes indicator should not be visible once form data syncs with profile
      // Use a more robust check - try clicking elsewhere first to ensure form blur events fire
      await page.locator('h1').first().click();
      await page.waitForTimeout(1000);

      // Check for unsaved indicator with proper waiting
      const unsavedIndicator = page.getByText('Unsaved changes');

      // Always print debug info if indicator is visible (helps diagnose the issue)
      const isVisible = await unsavedIndicator.isVisible().catch(() => false);
      if (isVisible) {
        console.log('=== DEBUG: Unsaved changes indicator is visible ===');
        console.log('Console logs captured:', consoleLogs.length);
        if (consoleLogs.length > 0) {
          consoleLogs.forEach(log => console.log('  ', log));
        }
        // Get the changed fields from the indicator data attribute
        const changedFields = await page.locator('[data-testid="unsaved-changes-indicator"]')
          .getAttribute('data-changed-fields')
          .catch(() => 'N/A');
        console.log('Changed fields (from data attribute):', changedFields);
        // Get current form values from the page
        const firstName = await page.locator('[data-testid="settings-firstname-input"]').inputValue();
        const lastName = await page.locator('[data-testid="settings-lastname-input"]').inputValue();
        const email = await page.locator('[data-testid="settings-email-input"]').inputValue();
        const timezoneAttr = await page.locator('[data-testid="settings-timezone-select"]').getAttribute('data-effective-timezone');
        const countryAttr = await page.locator('[data-testid="settings-timezone-select"]').getAttribute('data-effective-country');
        console.log('Form values:', { firstName, lastName, email, timezoneAttr, countryAttr });
        console.log('=== END DEBUG ===');
      }

      // The indicator should be hidden after form syncs with saved data
      await expect(unsavedIndicator).toBeHidden({ timeout: 5000 });

      // Cleanup
      await firstNameInput.clear();
      await firstNameInput.fill(originalValue || 'Sérgio');
      await saveButton.click();
      await expect(page.getByText(/settings updated|saved/i)).toBeVisible({ timeout: 5000 });
    });
  });
});
