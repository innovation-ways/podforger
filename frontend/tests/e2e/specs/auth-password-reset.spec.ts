/**
 * E2E Tests: Password Reset Flow
 *
 * Tests the complete password reset flow:
 * 1. Request reset email at /auth/reset-password
 * 2. Set new password at /reset-password?token=...
 *
 * Updated for F070 NextAuth.js migration fix.
 */

import { test, expect } from '../fixtures';

test.describe('Password Reset Flow', () => {
  test.describe('Request Password Reset (forgot password)', () => {
    test.beforeEach(async ({ page }) => {
      await page.goto('/auth/reset-password');
    });

    test('should display password reset request form', async ({ page }) => {
      await expect(page.locator('text=Reset password').first()).toBeVisible();
      await expect(page.getByLabel('Email')).toBeVisible();
      await expect(page.getByRole('button', { name: 'Send reset link' })).toBeVisible();
    });

    test('should show success message after submitting email', async ({ page }) => {
      await page.getByLabel('Email').fill('user@example.com');
      await page.getByRole('button', { name: 'Send reset link' }).click();

      // Should show success message (regardless of whether email exists - prevents enumeration)
      // Wait for the success state with a longer timeout since it involves an API call
      // Note: CardTitle renders as div (generic), not a heading element
      await expect(page.getByText('Check your email')).toBeVisible({ timeout: 10000 });
    });

    test('should have back to sign in link', async ({ page }) => {
      const backLink = page.getByRole('link', { name: /back to sign in/i });
      await expect(backLink).toBeVisible();
      await expect(backLink).toHaveAttribute('href', '/auth/signin');
    });

    test('should navigate from login page forgot password link', async ({ page }) => {
      await page.goto('/auth/signin');
      await page.getByRole('link', { name: 'Forgot password?' }).click();

      await expect(page).toHaveURL('/auth/reset-password');
      await expect(page.locator('text=Reset password').first()).toBeVisible();
    });
  });

  test.describe('Set New Password (with token)', () => {
    test('should display new password form when token is present', async ({ page }) => {
      await page.goto('/reset-password?token=test-token-12345678901234567890');

      // Should show "Set new password" form, not email form
      await expect(page.locator('text=Set new password')).toBeVisible();
      await expect(page.getByTestId('new-password-input')).toBeVisible();
      await expect(page.getByTestId('confirm-password-input')).toBeVisible();
      await expect(page.getByTestId('reset-password-submit')).toBeVisible();
    });

    test('should have password visibility toggles', async ({ page }) => {
      await page.goto('/reset-password?token=test-token-12345678901234567890');

      // Password fields should start as hidden (type="password")
      const passwordInput = page.getByTestId('new-password-input');
      const confirmInput = page.getByTestId('confirm-password-input');

      await expect(passwordInput).toHaveAttribute('type', 'password');
      await expect(confirmInput).toHaveAttribute('type', 'password');
    });

    test('should validate password strength requirements', async ({ page }) => {
      await page.goto('/reset-password?token=test-token-12345678901234567890');

      // Submit with weak password (too short)
      await page.getByTestId('new-password-input').fill('short');
      await page.getByTestId('confirm-password-input').fill('short');
      await page.getByTestId('reset-password-submit').click();

      // Should show validation error (use specific error message class to avoid matching description text)
      await expect(page.locator('.text-destructive:has-text("at least 8 characters")')).toBeVisible();
    });

    test('should validate password confirmation matches', async ({ page }) => {
      await page.goto('/reset-password?token=test-token-12345678901234567890');

      // Submit with mismatched passwords
      await page.getByTestId('new-password-input').fill('SecurePass123!');
      await page.getByTestId('confirm-password-input').fill('DifferentPass123!');
      await page.getByTestId('reset-password-submit').click();

      // Should show mismatch error
      await expect(page.locator("text=don't match")).toBeVisible();
    });

    test('should have back to sign in link', async ({ page }) => {
      await page.goto('/reset-password?token=test-token-12345678901234567890');

      const backLink = page.getByRole('link', { name: /back to sign in/i });
      await expect(backLink).toBeVisible();
      await expect(backLink).toHaveAttribute('href', '/auth/signin');
    });

    test('should redirect to request page when no token', async ({ page }) => {
      await page.goto('/reset-password');

      // Should redirect to /auth/reset-password (email request page)
      await page.waitForURL('/auth/reset-password', { timeout: 5000 });
      await expect(page.locator('text=Reset password').first()).toBeVisible();
    });
  });

  test.describe('Complete Flow Integration', () => {
    test('should allow navigating through the reset flow', async ({ page }) => {
      // Step 1: Start at login
      await page.goto('/auth/signin');

      // Step 2: Click forgot password
      await page.getByRole('link', { name: 'Forgot password?' }).click();
      await expect(page).toHaveURL('/auth/reset-password');

      // Step 3: Submit email
      await page.getByLabel('Email').fill('test@example.com');
      await page.getByRole('button', { name: 'Send reset link' }).click();

      // Step 4: Should see success message (wait for API response or error handling)
      // Note: CardTitle renders as div (generic), not a heading element
      await expect(page.getByText('Check your email')).toBeVisible({ timeout: 10000 });

      // Step 5: Can go back to sign in
      await page.getByRole('link', { name: /back to sign in/i }).click();
      await expect(page).toHaveURL('/auth/signin');
    });

    test('should show proper form when coming from email link with token', async ({ page }) => {
      // Simulate clicking link from email
      await page.goto('/reset-password?token=valid-token-from-email-123456789');

      // Should show password entry form immediately
      await expect(page.locator('text=Set new password')).toBeVisible();
      await expect(page.getByTestId('new-password-input')).toBeVisible();
      await expect(page.getByTestId('confirm-password-input')).toBeVisible();
    });
  });
});
