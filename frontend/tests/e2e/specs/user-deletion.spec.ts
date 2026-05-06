/**
 * User Deletion E2E Tests
 * F092: User Profile Deletion
 *
 * End-to-end tests for the account deletion feature
 */

import { test, expect } from '../fixtures';

// ============================================================================
// Tests that require authentication
// ============================================================================

test.describe('User Deletion - F092', () => {
  let testUserEmail: string;
  const testPassword = 'password123';

  test.beforeEach(async ({ page, db, login }) => {
    // Create a test user and login
    testUserEmail = `deletion-test-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    await db.createVerifiedUser(testUserEmail, testPassword, { tier: 'free' });
    await login(testUserEmail, testPassword);
  });

  test.describe('Delete Account Section', () => {
    test('should display the delete account section on settings page', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // The danger zone section should be visible
      const dangerZone = page.getByTestId('delete-account-section');
      await expect(dangerZone).toBeVisible();

      // Danger Zone header should be visible
      await expect(page.getByText('Danger Zone')).toBeVisible();

      // Warning text should be visible
      await expect(
        page.getByText(/Deleting your account is permanent/i)
      ).toBeVisible();

      // Delete button should be visible
      await expect(page.getByTestId('delete-account-button')).toBeVisible();
    });

    test('should open confirmation dialog when clicking delete button', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Click the delete button
      await page.getByTestId('delete-account-button').click();

      // Dialog should appear
      await expect(page.getByText('Delete Your Account?')).toBeVisible();

      // Data to be deleted list should be visible
      await expect(page.getByText(/Your profile information/i)).toBeVisible();
      await expect(page.getByText(/All podcasts you created/i)).toBeVisible();
    });

    test('should close dialog when clicking cancel', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Open the dialog
      await page.getByTestId('delete-account-button').click();
      await expect(page.getByText('Delete Your Account?')).toBeVisible();

      // Click cancel
      await page.getByRole('button', { name: /cancel/i }).click();

      // Dialog should close
      await expect(page.getByText('Delete Your Account?')).not.toBeVisible();
    });

    test('should proceed to confirmation step', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Open the dialog
      await page.getByTestId('delete-account-button').click();

      // Click proceed
      await page.getByTestId('proceed-button').click();

      // Confirmation step should appear
      await expect(page.getByText('Confirm Deletion')).toBeVisible();
      await expect(page.getByTestId('delete-password-input')).toBeVisible();
      await expect(page.getByTestId('confirm-text-input')).toBeVisible();
    });

    test('should go back from confirmation to warning step', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();
      await expect(page.getByText('Confirm Deletion')).toBeVisible();

      // Click back
      await page.getByRole('button', { name: /back/i }).click();

      // Should be back at warning step
      await expect(page.getByText('Delete Your Account?')).toBeVisible();
    });
  });

  test.describe('Form Validation', () => {
    test('should disable delete button when password is empty', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();

      // Fill only confirmation text
      await page.getByTestId('confirm-text-input').fill('DELETE MY ACCOUNT');

      // Delete button should be disabled
      await expect(page.getByTestId('confirm-delete-button')).toBeDisabled();
    });

    test('should disable delete button when confirmation text is wrong', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();

      // Fill password and wrong confirmation text
      await page.getByTestId('delete-password-input').fill('password123');
      await page.getByTestId('confirm-text-input').fill('wrong text');

      // Delete button should be disabled
      await expect(page.getByTestId('confirm-delete-button')).toBeDisabled();
    });

    test('should enable delete button when all fields are valid', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();

      // Fill valid inputs
      await page.getByTestId('delete-password-input').fill('password123');
      await page.getByTestId('confirm-text-input').fill('DELETE MY ACCOUNT');

      // Delete button should be enabled
      await expect(page.getByTestId('confirm-delete-button')).toBeEnabled();
    });

    test('should show validation error for incorrect confirmation text', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();

      // Type wrong confirmation text
      await page.getByTestId('confirm-text-input').fill('wrong');

      // Validation error should appear
      await expect(page.getByText(/Text doesn't match/i)).toBeVisible();
    });

    test('should accept case-insensitive confirmation text', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();

      // Type lowercase confirmation
      await page.getByTestId('delete-password-input').fill('password123');
      await page.getByTestId('confirm-text-input').fill('delete my account');

      // Delete button should be enabled (case insensitive)
      await expect(page.getByTestId('confirm-delete-button')).toBeEnabled();
    });
  });

  test.describe('Optional Reason Field', () => {
    test('should allow entering an optional reason', async ({ page }) => {
      await page.goto('/dashboard/settings');
      await page.waitForLoadState('networkidle');

      // Navigate to confirmation step
      await page.getByTestId('delete-account-button').click();
      await page.getByTestId('proceed-button').click();

      // Fill the reason field
      await page.getByTestId('delete-reason-input').fill('Moving to another platform');

      // The text should be in the field
      await expect(page.getByTestId('delete-reason-input')).toHaveValue('Moving to another platform');
    });
  });
});

// ============================================================================
// Tests that don't require authentication (Sign-in page tests)
// ============================================================================

test.describe('User Deletion - Sign-in Page Messages', () => {
  test('should display account deleted message when redirected with deleted=true', async ({ page }) => {
    // Navigate directly to sign-in with deleted flag
    await page.goto('/auth/signin?deleted=true');

    // Account deleted message should be visible
    await expect(
      page.getByText(/Your account has been successfully deleted/i)
    ).toBeVisible();
  });

  test('should not display deleted message without parameter', async ({ page }) => {
    await page.goto('/auth/signin');

    // Account deleted message should not be visible
    await expect(
      page.getByText(/Your account has been successfully deleted/i)
    ).not.toBeVisible();
  });
});
