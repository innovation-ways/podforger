import { test, expect } from '../fixtures';

test.describe('Protected Routes', () => {
  test('should redirect unauthenticated user to login', async ({ page }) => {
    await page.goto('/dashboard');

    await expect(page).toHaveURL('/login');
  });

  test('should allow authenticated user to access dashboard', async ({ page }) => {
    // First login using the existing user from fixtures
    await page.goto('/login');
    await page.getByTestId('email-input').fill('existing@example.com');
    await page.getByTestId('password-input').fill('Password123!');
    await page.getByTestId('login-button').click();

    // After login, should be on dashboard
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should redirect to dashboard after login from protected route', async ({ page }) => {
    // Try to access protected route
    await page.goto('/podcasts');

    // Should redirect to login
    await expect(page).toHaveURL('/login');

    // Use existing@example.com with Password123! to match fixtures
    await page.getByTestId('email-input').fill('existing@example.com');
    await page.getByTestId('password-input').fill('Password123!');
    await page.getByTestId('login-button').click();

    // Current behavior: login always redirects to dashboard
    // Note: redirect-to-original feature may be added in the future
    await expect(page).toHaveURL('/dashboard');
  });
});
