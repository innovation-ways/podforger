import { test, expect } from '../fixtures';

test.describe('Password Reset', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/reset-password');
  });

  test('should display password reset form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Reset Password');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('reset-button')).toBeVisible();
  });

  test('should send reset email successfully', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('reset-button').click();

    await expect(page.getByTestId('success-message')).toContainText(
      'Password reset email sent'
    );
  });

  test('should validate email format', async ({ page }) => {
    // Use email with @ but invalid format (missing domain extension)
    // HTML5 type="email" may be more lenient than Zod
    await page.getByTestId('email-input').fill('invalid@email');
    await page.getByTestId('reset-button').click();

    await expect(page.locator('text=Invalid email format')).toBeVisible();
  });

  test('should allow sending another reset email', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('reset-button').click();

    await expect(page.getByTestId('success-message')).toBeVisible();

    await page.locator('text=Send another email').click();

    await expect(page.getByTestId('email-input')).toBeVisible();
  });
});
