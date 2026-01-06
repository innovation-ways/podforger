import { test, expect } from '../fixtures';

test.describe('Theme Toggle', () => {
  test('should toggle between light and dark theme', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');

    const themeToggle = page.getByTestId('theme-toggle');
    await expect(themeToggle).toBeVisible();

    const html = page.locator('html');

    // The app defaults to dark mode, so initially should be in dark mode
    // Wait for theme to be applied (next-themes applies after hydration)
    await page.waitForTimeout(500);

    // Get the initial theme state
    const initialIsDark = await html.evaluate((el) => el.classList.contains('dark'));

    // Toggle the theme
    await themeToggle.click();
    await page.waitForTimeout(300);

    // Theme should have changed
    if (initialIsDark) {
      // Was dark, now should be light
      await expect(html).not.toHaveClass(/dark/);
    } else {
      // Was light, now should be dark
      await expect(html).toHaveClass(/dark/);
    }

    // Toggle back
    await themeToggle.click();
    await page.waitForTimeout(300);

    // Should be back to initial state
    if (initialIsDark) {
      await expect(html).toHaveClass(/dark/);
    } else {
      await expect(html).not.toHaveClass(/dark/);
    }
  });

  test('should persist theme preference', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(500);

    const html = page.locator('html');

    // Get initial state
    const initialIsDark = await html.evaluate((el) => el.classList.contains('dark'));

    // Toggle theme
    await page.getByTestId('theme-toggle').click();
    await page.waitForTimeout(300);

    // Verify toggle worked
    const newIsDark = await html.evaluate((el) => el.classList.contains('dark'));
    expect(newIsDark).toBe(!initialIsDark);

    // Navigate to another page (using NextAuth signin page)
    await page.goto('/auth/signin');
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(500);

    // Theme should persist - should still be in the toggled state
    const persistedIsDark = await page.locator('html').evaluate((el) => el.classList.contains('dark'));
    expect(persistedIsDark).toBe(newIsDark);
  });

  test('should respect system theme preference', async ({ page }) => {
    // Set dark mode preference
    await page.emulateMedia({ colorScheme: 'dark' });

    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(500);

    // Should use dark mode
    await expect(page.locator('html')).toHaveClass(/dark/);
  });
});
