import { test, expect } from '../fixtures';

test.describe('User Login', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
  });

  test('should display login form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Log In');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('password-input')).toBeVisible();
    await expect(page.getByTestId('login-button')).toBeVisible();
    await expect(page.locator('text=Forgot password?')).toBeVisible();
    await expect(page.getByTestId('form-signup-link')).toBeVisible();
  });

  test('should successfully log in existing user', async ({ page }) => {
    await page.getByTestId('email-input').fill('existing@example.com');
    await page.getByTestId('password-input').fill('Password123!');  // Matches fixtures.ts
    await page.getByTestId('login-button').click();

    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should display error for invalid credentials', async ({ page }) => {
    await page.getByTestId('email-input').fill('wrong@example.com');
    await page.getByTestId('password-input').fill('WrongPass123!');
    await page.getByTestId('login-button').click();

    await expect(page.locator('text=/Invalid credentials/i')).toBeVisible();
    await expect(page).toHaveURL('/login');
  });

  test('should validate required fields', async ({ page }) => {
    await page.getByTestId('login-button').click();

    await expect(page.locator('text=Email is required')).toBeVisible();
    await expect(page.locator('text=Password is required')).toBeVisible();
  });

  test('should navigate to registration page', async ({ page }) => {
    await page.getByTestId('form-signup-link').click();
    await expect(page).toHaveURL('/register');
  });

  test('should navigate to password reset page', async ({ page }) => {
    await page.locator('text=Forgot password?').click();
    await expect(page).toHaveURL('/reset-password');
  });

  test('should be keyboard accessible', async ({ page }) => {
    // Focus the email field directly first
    await page.getByTestId('email-input').focus();
    await page.keyboard.type('existing@example.com');  // Use existing user from fixtures
    await page.keyboard.press('Tab');
    await page.keyboard.type('Password123!');  // Matches fixtures.ts
    // Tab order: password -> "Forgot password?" link -> submit button
    await page.keyboard.press('Tab');  // To "Forgot password?" link
    await page.keyboard.press('Tab');  // To submit button
    await page.keyboard.press('Enter');

    await expect(page).toHaveURL('/dashboard');
  });
});
