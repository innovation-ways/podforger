import { test, expect } from '../fixtures';

test.describe('User Login', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/auth/signin');
  });

  test('should display login form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Welcome back');
    await expect(page.locator('#email')).toBeVisible();
    await expect(page.locator('#password')).toBeVisible();
    await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible();
    await expect(page.locator('text=Forgot password?')).toBeVisible();
    await expect(page.locator('text=Create an account')).toBeVisible();
  });

  test('should successfully log in existing user', async ({ page, db }) => {
    // Create a test user for this specific test
    // Use password from commonPasswords list in database.ts
    const email = `login-test-${Date.now()}@e2e-test.local`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, {
      firstName: 'Login',
      lastName: 'Test',
    });

    await page.locator('#email').fill(email);
    await page.locator('#password').fill(password);
    await page.getByRole('button', { name: /sign in/i }).click();

    await expect(page).toHaveURL(/dashboard/, { timeout: 15000 });
  });

  test('should display error for invalid credentials', async ({ page }) => {
    await page.locator('#email').fill('wrong@example.com');
    await page.locator('#password').fill('WrongPass123!');
    await page.getByRole('button', { name: /sign in/i }).click();

    await expect(page.locator('text=/Invalid email or password/i')).toBeVisible({ timeout: 10000 });
    await expect(page).toHaveURL(/signin/);
  });

  test('should validate required fields', async ({ page }) => {
    // HTML5 validation will prevent form submission if fields are empty
    // The form uses required attribute, so we check for browser-native validation
    const emailInput = page.locator('#email');
    await page.getByRole('button', { name: /sign in/i }).click();

    // Check that we're still on the signin page (form didn't submit)
    await expect(page).toHaveURL(/signin/);
    // Check email field has validation state (required but empty)
    await expect(emailInput).toHaveAttribute('required', '');
  });

  test('should navigate to registration page', async ({ page }) => {
    await page.locator('text=Create an account').click();
    await expect(page).toHaveURL(/register/);
  });

  test('should navigate to password reset page', async ({ page }) => {
    await page.locator('text=Forgot password?').click();
    await expect(page).toHaveURL(/reset-password/);
  });

  test('should be keyboard accessible', async ({ page, db }) => {
    // Create a test user for this specific test
    // Use password from commonPasswords list in database.ts
    const email = `keyboard-test-${Date.now()}@e2e-test.local`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, {
      firstName: 'Keyboard',
      lastName: 'Test',
    });

    // Focus the email field directly first
    await page.locator('#email').focus();
    await page.keyboard.type(email);
    await page.keyboard.press('Tab');
    await page.keyboard.type(password);
    // Tab order: password -> "Forgot password?" link -> submit button
    await page.keyboard.press('Tab');  // To "Forgot password?" link
    await page.keyboard.press('Tab');  // To submit button
    await page.keyboard.press('Enter');

    await expect(page).toHaveURL(/dashboard/, { timeout: 15000 });
  });
});
