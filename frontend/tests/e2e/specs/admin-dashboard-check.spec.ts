import { test, expect } from '../fixtures';

test.describe('Admin Dashboard Comprehensive Check', () => {
  test.beforeEach(async ({ page, login, db }) => {
    const email = `admin-check-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    await page.goto('/admin');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should load admin dashboard successfully', async ({ page }) => {
    // Verify we're on admin panel
    const url = page.url();
    expect(url).toContain('/admin');

    // Dashboard should display heading or main content area
    const dashboardHeading = page.getByRole('heading', { name: /Dashboard/i });
    await expect(dashboardHeading).toBeVisible({ timeout: 10000 });
  });

  test('should display main navigation menu items', async ({ page }) => {
    // Key menu items should be visible in the sidebar
    // Users
    await expect(page.locator('a[href="#/users"]')).toBeVisible({ timeout: 5000 });
    // Podcasts
    await expect(page.locator('a[href="#/podcasts"]')).toBeVisible({ timeout: 5000 });
    // Episodes
    await expect(page.locator('a[href="#/episodes"]')).toBeVisible({ timeout: 5000 });
  });

  test('should navigate to Users view', async ({ page }) => {
    await page.click('a[href="#/users"]');
    await page.waitForTimeout(1000);
    await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible({ timeout: 5000 });
  });

  test('should navigate to Podcasts view', async ({ page }) => {
    await page.click('a[href="#/podcasts"]');
    await page.waitForTimeout(1000);
    await expect(page.getByRole('heading', { name: /Podcasts/i })).toBeVisible({ timeout: 5000 });
  });

  test('should navigate to Episodes view', async ({ page }) => {
    await page.click('a[href="#/episodes"]');
    await page.waitForTimeout(1000);
    await expect(page.getByRole('heading', { name: /Episodes/i })).toBeVisible({ timeout: 5000 });
  });

  test('should not have authentication errors on page load', async ({ page }) => {
    const errors: string[] = [];

    // Track console errors
    page.on('console', msg => {
      if (msg.type() === 'error') {
        const text = msg.text();
        if (
          text.includes('401') ||
          text.includes('403') ||
          text.includes('Unauthorized')
        ) {
          errors.push(text);
        }
      }
    });

    // Navigate to a few key views and check for auth errors
    const views = ['#/users', '#/podcasts', '#/episodes'];

    for (const view of views) {
      await page.goto(`/admin${view}`);
      await page.waitForTimeout(1500);
    }

    // No auth errors should have occurred
    expect(errors).toHaveLength(0);
  });

  test('should track API responses for errors', async ({ page }) => {
    const apiErrors: Array<{ url: string; status: number }> = [];

    // Track API responses
    page.on('response', async response => {
      const url = response.url();
      const status = response.status();

      // Only track backend API calls that are actual errors (not 404 for missing data)
      if (url.includes('localhost:8000') || url.includes('localhost:8088')) {
        if (status === 401 || status === 403 || status === 500) {
          apiErrors.push({ url, status });
        }
      }
    });

    // Navigate to key views
    await page.click('a[href="#/users"]');
    await page.waitForTimeout(1500);
    await page.click('a[href="#/podcasts"]');
    await page.waitForTimeout(1500);
    await page.click('a[href="#/episodes"]');
    await page.waitForTimeout(1500);

    // No critical API errors should have occurred
    expect(apiErrors).toHaveLength(0);
  });
});
