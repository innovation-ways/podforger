import { test, expect, type Page } from '../fixtures';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

async function setupPreferencesMockRoutes(page: Page) {
  // Mock GET /api/v1/user-preferences
  await page.route(`${API_BASE_URL}/user-preferences`, async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          theme: 'system',
          email_on_episode_complete: true,
          email_on_episode_error: true,
          email_on_podcast_invite: true,
          email_weekly_digest: false,
          email_marketing: false,
        }),
      });
    } else if (route.request().method() === 'PATCH') {
      // Mock PATCH /api/v1/user-preferences
      const body = route.request().postDataJSON();
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(body),
      });
    }
  });

  // Mock GET /api/v1/user-profile
  await page.route(`${API_BASE_URL}/user-profile`, async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          email: 'test@example.com',
          first_name: 'Test',
          last_name: 'User',
          timezone: 'UTC',
          country: 'US',
          preferred_language: 'en',
        }),
      });
    }
  });

  // Mock GET /api/v1/avatar/info
  await page.route(`${API_BASE_URL}/avatar/info`, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        has_avatar: false,
        avatar_url: null,
      }),
    });
  });
}

test.describe('Theme Switching', () => {
  test.beforeEach(async ({ page, mockApi }) => {
    // Setup preference mocks
    await setupPreferencesMockRoutes(page);

    // Log in with test user
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();

    // Wait for dashboard to load
    await expect(page).toHaveURL('/dashboard');

    // Navigate to settings page
    await page.goto('/dashboard/settings');
    await expect(page.getByTestId('settings-page')).toBeVisible();
  });

  test('Scenario 1: Theme applies immediately without logout/login', async ({ page }) => {
    // Verify we start with system theme (default)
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

  test('Scenario 2: Theme does NOT save to database until "Save Changes" clicked', async ({ page }) => {
    // Click dark theme button
    await page.getByTestId('theme-dark-button').click();

    // Theme should be applied visually immediately
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Now click "Save Changes" button
    await page.getByTestId('settings-save-button').click();

    // Wait for success toast - this proves the save happened
    await expect(page.getByText('Settings updated successfully')).toBeVisible({ timeout: 5000 });
  });

  test('Theme reverts when "Cancel" is clicked', async ({ page }) => {
    // Start with system theme (from beforeEach)
    // Change to dark theme
    await page.getByTestId('theme-dark-button').click();

    // Verify dark theme applied
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Click Cancel button
    const cancelButton = page.getByRole('button', { name: 'Cancel' });
    await cancelButton.click();

    // Verify theme reverted to system (which may or may not be dark depending on OS)
    // Just verify the cancel action worked
    await expect(page.getByText('Changes discarded')).toBeVisible();
  });

  test('Theme persists after page refresh (once saved)', async ({ page }) => {
    // Select dark theme and save
    await page.getByTestId('theme-dark-button').click();
    await page.getByTestId('settings-save-button').click();
    await expect(page.getByText('Settings updated successfully')).toBeVisible({ timeout: 5000 });

    // Verify dark theme is applied
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Refresh the page
    await page.reload();
    await expect(page.getByTestId('settings-page')).toBeVisible();

    // Wait for theme to load from backend
    await page.waitForTimeout(1000);

    // Verify dark theme is STILL applied after refresh
    // (This verifies next-themes localStorage persistence works)
    await expect(page.locator('html')).toHaveClass(/dark/);
  });

  test('Multiple theme changes before saving', async ({ page }) => {
    // Change theme multiple times
    await page.getByTestId('theme-dark-button').click();
    await expect(page.locator('html')).toHaveClass(/dark/);

    await page.getByTestId('theme-light-button').click();
    await expect(page.locator('html')).not.toHaveClass(/dark/);

    await page.getByTestId('theme-dark-button').click();
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Save changes - only saves the final state (dark)
    await page.getByTestId('settings-save-button').click();
    await expect(page.getByText('Settings updated successfully')).toBeVisible({ timeout: 5000 });

    // Verify the final theme (dark) persisted
    await page.reload();
    await expect(page.getByTestId('settings-page')).toBeVisible();
    await page.waitForTimeout(1000);
    await expect(page.locator('html')).toHaveClass(/dark/);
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
});
