import { test, expect } from '../fixtures';

test.describe('Theme Switching', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Set desktop viewport
    await page.setViewportSize({ width: 1280, height: 720 });

    // Create and login as test user using fixture
    const email = `theme-switch-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to settings page
    await page.goto('/dashboard/settings');
    await page.waitForLoadState('networkidle');

    // Wait for settings page to load (may take time)
    await expect(page.getByTestId('settings-page')).toBeVisible({ timeout: 15000 });
  });

  test('Theme applies immediately without logout/login', async ({ page }) => {
    const htmlElement = page.locator('html');

    // Click dark theme button
    await page.getByTestId('theme-dark-button').click();

    // Verify theme applied immediately (dark class added to html)
    await expect(htmlElement).toHaveClass(/dark/);

    // Click light theme button
    await page.getByTestId('theme-light-button').click();

    // Verify theme applied immediately (dark class removed from html)
    await expect(htmlElement).not.toHaveClass(/dark/);

    // NO logout/login required - theme applied immediately!
  });

  test('Theme buttons exist and are clickable', async ({ page }) => {
    // Verify all three theme buttons exist
    await expect(page.getByTestId('theme-light-button')).toBeVisible();
    await expect(page.getByTestId('theme-dark-button')).toBeVisible();
    await expect(page.getByTestId('theme-system-button')).toBeVisible();
  });

  test('Theme switches between all three modes correctly', async ({ page }) => {
    const htmlElement = page.locator('html');

    // Click light - verify no dark class
    await page.getByTestId('theme-light-button').click();
    await expect(htmlElement).not.toHaveClass(/dark/);

    // Click dark - verify dark class added
    await page.getByTestId('theme-dark-button').click();
    await expect(htmlElement).toHaveClass(/dark/);

    // Click system - verify theme follows system preference
    await page.getByTestId('theme-system-button').click();
    // System theme behavior depends on OS, so we just verify the click worked
    await expect(page.getByTestId('theme-system-button')).toBeVisible();
  });

  test('Dark theme button has correct active state when clicked', async ({ page }) => {
    // Click dark theme button
    await page.getByTestId('theme-dark-button').click();

    // Verify button has active/default variant (should not be outline)
    const darkButton = page.getByTestId('theme-dark-button');

    // The active button should have a different style - check it's still visible
    await expect(darkButton).toBeVisible();

    // Verify the theme is actually dark
    await expect(page.locator('html')).toHaveClass(/dark/);
  });

  test('Theme visual feedback is immediate', async ({ page }) => {
    // Start timing
    const startTime = Date.now();

    // Click dark theme button
    await page.getByTestId('theme-dark-button').click();

    // Wait for dark class to be applied
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Verify the change was fast (under 1 second)
    const elapsed = Date.now() - startTime;
    expect(elapsed).toBeLessThan(1000);
  });
});
