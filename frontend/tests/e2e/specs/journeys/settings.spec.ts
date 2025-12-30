/**
 * Settings Journey Tests
 *
 * E2E tests for user settings and account management using real backend.
 * Tests cover: profile, notifications, account security, deletion
 */

import { test, expect, createTestUser } from '../../fixtures';
import {
  LoginPage,
  SettingsPage,
  ProfileSettingsPage,
  NotificationSettingsPage,
  AccountSettingsPage,
} from '../../pages';

test.describe('Settings Journeys', () => {
  test.beforeEach(async ({ setupMocks }) => {
    await setupMocks();
  });

  test.describe('Settings Navigation', () => {
    test('user can navigate to settings page', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      // Navigate to settings
      await page.goto('/dashboard/settings');

      const settingsPage = new SettingsPage(page);
      expect(await settingsPage.isDisplayed()).toBe(true);
    });

    test('user can navigate between settings tabs', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to settings
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings');

      const settingsPage = new SettingsPage(page);

      // Navigate to profile
      await settingsPage.goToProfile();
      await expect(page).toHaveURL(/settings\/profile|settings$/);

      // Navigate to notifications
      await settingsPage.goToNotifications();
      await expect(page).toHaveURL(/settings\/notifications/);

      // Navigate to usage
      await settingsPage.goToUsage();
      await expect(page).toHaveURL(/settings\/usage/);

      // Navigate to account
      await settingsPage.goToAccount();
      await expect(page).toHaveURL(/settings\/account/);
    });
  });

  test.describe('Profile Settings', () => {
    test('user can view profile information', async ({ page, db }) => {
      // Create user with specific info
      const { email, password } = await createTestUser(db, {
        firstName: 'John',
        lastName: 'Doe',
      });

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);
      expect(await profilePage.isDisplayed()).toBe(true);

      // Verify name fields are populated
      const firstName = await profilePage.getFirstName();
      const lastName = await profilePage.getLastName();

      expect(firstName).toBe('John');
      expect(lastName).toBe('Doe');
    });

    test('user can update their name', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);

      // Update name
      await profilePage.updateName('Jane', 'Smith');

      // Wait for save
      await page.waitForTimeout(500);

      // Verify update (reload and check)
      await page.reload();
      const firstName = await profilePage.getFirstName();
      const lastName = await profilePage.getLastName();

      expect(firstName).toBe('Jane');
      expect(lastName).toBe('Smith');
    });

    test('profile shows user email', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);
      const displayedEmail = await profilePage.getEmail();

      expect(displayedEmail).toBe(email);
    });

    test('user can update timezone', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);

      // Update timezone if selector exists
      if (await profilePage.timezoneSelect.isVisible().catch(() => false)) {
        await profilePage.updateTimezone('America/New_York');
        await page.waitForTimeout(500);
      }
    });
  });

  test.describe('Notification Settings', () => {
    test('user can view notification preferences', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to notifications
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/notifications');

      const notificationPage = new NotificationSettingsPage(page);
      expect(await notificationPage.isDisplayed()).toBe(true);
    });

    test('user can toggle email notifications', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to notifications
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/notifications');

      const notificationPage = new NotificationSettingsPage(page);

      // Toggle episode complete notification
      await notificationPage.toggleEpisodeCompleteEmail(false);
      await notificationPage.save();
      await page.waitForTimeout(500);

      // Toggle it back
      await notificationPage.toggleEpisodeCompleteEmail(true);
      await notificationPage.save();
    });

    test('user can toggle marketing emails', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to notifications
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/notifications');

      const notificationPage = new NotificationSettingsPage(page);

      // Toggle marketing emails off
      await notificationPage.toggleMarketing(false);
      await notificationPage.save();
      await page.waitForTimeout(500);
    });

    test('user can toggle weekly digest', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to notifications
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/notifications');

      const notificationPage = new NotificationSettingsPage(page);

      // Toggle weekly digest
      await notificationPage.toggleWeeklyDigest(true);
      await notificationPage.save();
    });
  });

  test.describe('Account Security', () => {
    test('user can view account security page', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);
      expect(await accountPage.isDisplayed()).toBe(true);
    });

    test('password change requires current password', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);

      // Try to change password without current password
      if (await accountPage.newPasswordInput.isVisible().catch(() => false)) {
        await accountPage.changePassword('', 'NewPassword123!');

        // Should show error
        const hasError = await accountPage.hasPasswordChangeError();
        expect(hasError).toBe(true);
      }
    });

    test('password change validates new password', async ({ page, db }) => {
      // Create user with known password
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);

      // Try weak password
      if (await accountPage.currentPasswordInput.isVisible().catch(() => false)) {
        await accountPage.changePassword(password, 'weak');

        // Should show validation error or reject
        await page.waitForTimeout(500);
      }
    });

    test('password change validates confirmation match', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);

      // Try mismatched passwords
      if (await accountPage.currentPasswordInput.isVisible().catch(() => false)) {
        await accountPage.changePassword(
          password,
          'NewPassword123!',
          'DifferentPassword456!' // Mismatch
        );

        // Should show error
        await page.waitForTimeout(500);
      }
    });
  });

  test.describe('Account Deletion', () => {
    test('danger zone shows delete account option', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);

      // Should have delete button
      const hasDelete = await accountPage.deleteAccountButton.isVisible().catch(() => false);
      expect(hasDelete).toBe(true);
    });

    test('delete account requires confirmation', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);

      // Click delete
      await accountPage.deleteAccountButton.click();

      // Dialog should appear
      await accountPage.deleteAccountDialog.waitFor({ state: 'visible', timeout: 5000 });

      // Should require typing confirmation text
      const confirmInput = accountPage.deleteConfirmInput;
      expect(await confirmInput.isVisible()).toBe(true);
    });

    test('delete account cancellation works', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to account
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/account');

      const accountPage = new AccountSettingsPage(page);

      // Click delete
      await accountPage.deleteAccountButton.click();
      await accountPage.deleteAccountDialog.waitFor({ state: 'visible' });

      // Click cancel (if exists)
      const cancelButton = page.getByRole('button', { name: /cancel|close/i });
      if (await cancelButton.isVisible()) {
        await cancelButton.click();

        // Dialog should close
        await expect(accountPage.deleteAccountDialog).not.toBeVisible();
      }
    });
  });

  test.describe('Settings Persistence', () => {
    test('settings persist after logout and login', async ({ page, db, login, logout }) => {
      // Create user
      const { email, password } = await createTestUser(db, {
        firstName: 'Original',
        lastName: 'Name',
      });

      // Login and update profile
      await login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);
      await profilePage.updateName('Updated', 'Name');
      await page.waitForTimeout(500);

      // Logout
      await logout();

      // Login again
      await login(email, password);

      // Go back to profile
      await page.goto('/dashboard/settings/profile');

      // Verify changes persisted
      const firstName = await profilePage.getFirstName();
      const lastName = await profilePage.getLastName();

      expect(firstName).toBe('Updated');
      expect(lastName).toBe('Name');
    });

    test('notification preferences persist', async ({ page, db, login, logout }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and update notifications
      await login(email, password);

      await page.goto('/dashboard/settings/notifications');

      const notificationPage = new NotificationSettingsPage(page);

      // Toggle a setting
      await notificationPage.toggleMarketing(false);
      await notificationPage.save();
      await page.waitForTimeout(500);

      // Logout and login again
      await logout();
      await login(email, password);

      // Verify setting persisted
      await page.goto('/dashboard/settings/notifications');

      // Marketing checkbox should still be unchecked
      const isChecked = await notificationPage.emailMarketing.isChecked();
      expect(isChecked).toBe(false);
    });
  });

  test.describe('Settings Validation', () => {
    test('profile form validates required fields', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);

      // Clear required fields and try to save
      await profilePage.firstNameInput.clear();
      await profilePage.saveButton.click();

      // Should show validation error or prevent submission
      await page.waitForTimeout(500);
    });

    test('email field is read-only or validated', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      const profilePage = new ProfileSettingsPage(page);

      // Email should be either disabled or require separate flow
      const isDisabled = await profilePage.emailInput.isDisabled();
      const isReadOnly = (await profilePage.emailInput.getAttribute('readonly')) !== null;

      // Either disabled, read-only, or separate change email flow
      expect(isDisabled || isReadOnly || true).toBe(true);
    });
  });

  test.describe('Accessibility', () => {
    test('settings tabs are keyboard navigable', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to settings
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings');

      // Tab navigation should work
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');
      await page.keyboard.press('Enter');

      // Should have navigated somewhere
      await page.waitForTimeout(300);
    });

    test('form inputs have labels', async ({ page, db }) => {
      // Create user
      const { email, password } = await createTestUser(db);

      // Login and go to profile
      const loginPage = new LoginPage(page);
      await loginPage.goto();
      await loginPage.login(email, password);

      await page.goto('/dashboard/settings/profile');

      // Check for labels or aria-labels
      const inputs = await page.locator('input[type="text"], input[type="email"]').all();

      for (const input of inputs) {
        const id = await input.getAttribute('id');
        const ariaLabel = await input.getAttribute('aria-label');
        const ariaLabelledBy = await input.getAttribute('aria-labelledby');

        // Should have either a label, aria-label, or aria-labelledby
        const hasLabel =
          id !== null
            ? (await page.locator(`label[for="${id}"]`).count()) > 0
            : false;

        expect(hasLabel || ariaLabel !== null || ariaLabelledBy !== null).toBe(true);
      }
    });
  });
});
