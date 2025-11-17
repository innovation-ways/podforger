import { test, expect } from '../fixtures';

test.describe('Protected Routes', () => {
  test('should redirect unauthenticated user to login', async ({ page }) => {
    await page.goto('/dashboard');

    await expect(page).toHaveURL('/login');
  });

  test('should allow authenticated user to access dashboard', async ({ page, context }) => {
    await context.addCookies([
      {
        name: 'access_token',
        value: 'mock-jwt-token',
        domain: 'localhost',
        path: '/',
      },
    ]);

    await page.goto('/dashboard');

    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should redirect to original page after login', async ({ page }) => {
    await page.goto('/podcasts');

    await expect(page).toHaveURL('/login');

    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL('/podcasts');
  });
});
