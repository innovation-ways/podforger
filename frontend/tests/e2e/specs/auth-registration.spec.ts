import { test, expect } from '../fixtures';

test.describe('User Registration', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/register');
  });

  test('should display registration form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Create your account');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('password-input')).toBeVisible();
    await expect(page.getByTestId('confirm-password-input')).toBeVisible();
    await expect(page.getByTestId('register-button')).toBeVisible();
  });

  // Skip: Registration requires direct CORS call to backend which fails in some dev environments
  test.skip('should successfully register new user', async ({ page }) => {
    // Use truly unique email not pre-registered in fixtures
    const uniqueEmail = `newuser_${Date.now()}@example.com`;
    await page.getByTestId('email-input').fill(uniqueEmail);
    await page.getByTestId('password-input').fill('SecurePassword123!');  // 12+ chars
    await page.getByTestId('confirm-password-input').fill('SecurePassword123!');
    await page.getByTestId('register-button').click();

    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should validate email format', async ({ page }) => {
    // Use email with @ but invalid format (missing domain extension)
    // HTML5 type="email" may be more lenient than Zod
    await page.getByTestId('email-input').fill('invalid@email');
    await page.getByTestId('password-input').fill('SecurePassword123!');
    await page.getByTestId('confirm-password-input').fill('SecurePassword123!');
    await page.getByTestId('register-button').click();

    // Zod validation message is "Invalid email format"
    await expect(page.locator('text=Invalid email format')).toBeVisible();
  });

  test('should validate password strength', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('weak');
    await page.getByTestId('confirm-password-input').fill('weak');
    await page.getByTestId('register-button').click();

    // Actual validation requires 12 characters
    await expect(page.locator('text=/Password must be at least 12 characters/i')).toBeVisible();
  });

  test('should validate password confirmation match', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('SecurePassword123!');  // 12+ chars
    await page.getByTestId('confirm-password-input').fill('DifferentPassword!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Passwords don\'t match/i')).toBeVisible();
  });

  test('should display error for duplicate email', async ({ page }) => {
    // Use demo user from E2E seed data (demo@podforger.dev exists in database)
    await page.getByTestId('email-input').fill('demo@podforger.dev');
    await page.getByTestId('password-input').fill('SecurePassword123!');  // 12+ chars
    await page.getByTestId('confirm-password-input').fill('SecurePassword123!');
    await page.getByTestId('register-button').click();

    // Expect error message about duplicate email
    // Backend returns 400 with "Email already registered" or similar message
    await expect(page.locator('text=/already registered|already in use|already exists/i').first()).toBeVisible();
  });

  // Skip: Registration requires direct CORS call to backend which fails in some dev environments
  test.skip('should be keyboard accessible', async ({ page }) => {
    // Focus fields directly to avoid tab order issues
    const uniqueEmail = `keyboard_${Date.now()}@example.com`;
    await page.getByTestId('email-input').focus();
    await page.keyboard.type(uniqueEmail);
    await page.keyboard.press('Tab');
    await page.keyboard.type('SecurePassword123!');  // 12+ chars for validation
    await page.keyboard.press('Tab');
    await page.keyboard.type('SecurePassword123!');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');

    await expect(page).toHaveURL('/dashboard');
  });

  // Skip: Registration requires direct CORS call to backend which fails in some dev environments
  test.skip('should work on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });

    const uniqueEmail = `mobile_${Date.now()}@example.com`;
    await page.getByTestId('email-input').fill(uniqueEmail);
    await page.getByTestId('password-input').fill('SecurePassword123!');  // 12+ chars
    await page.getByTestId('confirm-password-input').fill('SecurePassword123!');
    await page.getByTestId('register-button').click();

    await expect(page).toHaveURL('/dashboard');
  });
});
