import { test, expect } from '../fixtures';

test.describe('Theme Toggle', () => {
  test('should toggle between light and dark theme', async ({ page }) => {
    await page.goto('/');

    const themeToggle = page.getByTestId('theme-toggle');
    await expect(themeToggle).toBeVisible();

    const html = page.locator('html');

    // Toggle to dark mode
    await themeToggle.click();
    await expect(html).toHaveClass(/dark/);

    // Toggle back to light mode
    await themeToggle.click();
    await expect(html).not.toHaveClass(/dark/);
  });

  test('should persist theme preference', async ({ page }) => {
    await page.goto('/');

    // Set dark mode
    await page.getByTestId('theme-toggle').click();
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Navigate to another page (using NextAuth signin page)
    await page.goto('/auth/signin');

    // Theme should persist
    await expect(page.locator('html')).toHaveClass(/dark/);
  });

  test('should respect system theme preference', async ({ page }) => {
    // Set dark mode preference
    await page.emulateMedia({ colorScheme: 'dark' });

    await page.goto('/');

    // Should use dark mode
    await expect(page.locator('html')).toHaveClass(/dark/);
  });
});
