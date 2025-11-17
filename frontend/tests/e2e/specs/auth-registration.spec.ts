import { test, expect } from '../fixtures';

test.describe('User Registration', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/register');
  });

  test('should display registration form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Sign Up');
    await expect(page.getByTestId('email-input')).toBeVisible();
    await expect(page.getByTestId('password-input')).toBeVisible();
    await expect(page.getByTestId('confirm-password-input')).toBeVisible();
    await expect(page.getByTestId('register-button')).toBeVisible();
  });

  test('should successfully register new user', async ({ page }) => {
    await page.getByTestId('email-input').fill('newuser@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should validate email format', async ({ page }) => {
    await page.getByTestId('email-input').fill('invalid-email');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=Invalid email format')).toBeVisible();
  });

  test('should validate password strength', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('weak');
    await page.getByTestId('confirm-password-input').fill('weak');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Password must be at least 8 characters/i')).toBeVisible();
  });

  test('should validate password confirmation match', async ({ page }) => {
    await page.getByTestId('email-input').fill('user@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('DifferentPass123!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Passwords don\'t match/i')).toBeVisible();
  });

  test('should display error for duplicate email', async ({ page }) => {
    await page.getByTestId('email-input').fill('existing@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page.locator('text=/Email already registered/i')).toBeVisible();
  });

  test('should be keyboard accessible', async ({ page }) => {
    await page.keyboard.press('Tab');
    await page.keyboard.type('user@example.com');
    await page.keyboard.press('Tab');
    await page.keyboard.type('SecurePass123!');
    await page.keyboard.press('Tab');
    await page.keyboard.type('SecurePass123!');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');

    await expect(page).toHaveURL('/dashboard');
  });

  test('should work on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });

    await page.getByTestId('email-input').fill('mobile@example.com');
    await page.getByTestId('password-input').fill('SecurePass123!');
    await page.getByTestId('confirm-password-input').fill('SecurePass123!');
    await page.getByTestId('register-button').click();

    await expect(page).toHaveURL('/dashboard');
  });
});
