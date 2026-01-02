import { test, expect } from '../fixtures';

test.describe('Protected Routes', () => {
  test('should redirect unauthenticated user to login', async ({ page }) => {
    await page.goto('/dashboard');

    // NextAuth redirects to /auth/signin with callbackUrl query parameter
    await expect(page).toHaveURL(/auth\/signin/);
  });

  test('should allow authenticated user to access dashboard', async ({ page }) => {
    // Login using demo user from E2E seed data (demo@podforger.dev / password123)
    await page.goto('/auth/signin');
    await page.getByLabel(/email/i).fill('demo@podforger.dev');
    await page.getByLabel(/password/i).fill('password123');
    await page.getByRole('button', { name: /sign in/i }).click();

    // After login, should be on dashboard
    await expect(page).toHaveURL('/dashboard');
    await expect(page.locator('h1')).toContainText('Hello,');
  });

  test('should redirect back to original route after login', async ({ page }) => {
    // Try to access a valid protected route (library page)
    await page.goto('/dashboard/library');

    // Should redirect to login with callbackUrl
    await expect(page).toHaveURL(/auth\/signin/);

    // Login with demo user from E2E seed data
    await page.getByLabel(/email/i).fill('demo@podforger.dev');
    await page.getByLabel(/password/i).fill('password123');
    await page.getByRole('button', { name: /sign in/i }).click();

    // NextAuth redirects back to the original protected route
    await expect(page).toHaveURL(/dashboard\/library/);
  });
});
