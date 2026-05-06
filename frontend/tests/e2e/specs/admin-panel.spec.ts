import { test, expect } from '../fixtures';

/**
 * E2E Tests for Admin Panel
 *
 * Tests cover:
 * - Admin access and dashboard visibility
 * - Navigation to various admin sections
 * - RSS Sources management
 * - User management navigation
 * - Form validation
 */

test.describe('Admin Panel', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as admin user
    const email = `admin-panel-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);

    // Navigate to admin panel
    await page.goto('/admin');
    await page.waitForLoadState('networkidle');

    // Wait for React Admin to fully initialize
    await page.waitForTimeout(2000);
  });

  test('admin can access admin panel', async ({ page }) => {
    // Verify admin dashboard renders - check for menu items
    await expect(page.locator('a[href="#/rss-sources"]')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('a[href="#/casters"]')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('a[href="#/llm-configs"]')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('a[href="#/users"]')).toBeVisible({ timeout: 5000 });
  });

  test('admin can navigate to RSS sources list', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('a[href="#/rss-sources"]');
    await page.waitForURL(/admin#\/rss-sources/, { timeout: 10000 });

    // Verify we're on RSS Sources page - look for the page title or content area
    await expect(page.getByRole('heading', { name: /RSS Sources/i })).toBeVisible({ timeout: 10000 });
  });

  test('admin can navigate to create RSS source page', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('a[href="#/rss-sources"]');
    await page.waitForURL(/admin#\/rss-sources/, { timeout: 10000 });

    // Wait for page to load
    await page.waitForTimeout(1000);

    // Click Create/Add button - look for button with "Add" text
    const createButton = page.getByRole('link', { name: /Add RSS Source/i });
    await expect(createButton).toBeVisible({ timeout: 10000 });
    await createButton.click();

    // Verify we're on create page
    await page.waitForURL(/admin#\/rss-sources\/create/, { timeout: 10000 });

    // Verify form fields are visible
    await expect(page.locator('input[name="name"]')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('input[name="feedUrl"]')).toBeVisible({ timeout: 5000 });
  });

  test('RSS source form shows validation errors for required fields', async ({ page }) => {
    // Navigate to create RSS source
    await page.click('a[href="#/rss-sources"]');
    await page.waitForURL(/admin#\/rss-sources/, { timeout: 10000 });

    const createButton = page.getByRole('link', { name: /Add RSS Source/i });
    await createButton.click();
    await page.waitForURL(/admin#\/rss-sources\/create/, { timeout: 10000 });

    // React Admin keeps Save button disabled until form is dirty
    // Fill one field to make form dirty, then submit to trigger validation on other fields
    await page.fill('input[name="name"]', 'Test Source');

    // Now Save button should be enabled
    const saveButton = page.getByRole('button', { name: /save/i });
    await expect(saveButton).toBeEnabled({ timeout: 5000 });
    await saveButton.click();

    // Verify validation error appears for feedUrl (React Admin shows "Required" helper text)
    await expect(page.getByText(/required/i).first()).toBeVisible({ timeout: 5000 });
  });

  test('RSS source form shows validation error for invalid URL', async ({ page }) => {
    // Navigate to create RSS source
    await page.click('a[href="#/rss-sources"]');
    await page.waitForURL(/admin#\/rss-sources/, { timeout: 10000 });

    const createButton = page.getByRole('link', { name: /Add RSS Source/i });
    await createButton.click();
    await page.waitForURL(/admin#\/rss-sources\/create/, { timeout: 10000 });

    // Fill form with valid name but invalid URL
    await page.fill('input[name="name"]', 'Test RSS Source');
    await page.fill('input[name="feedUrl"]', 'not-a-valid-url');

    // Submit form
    const saveButton = page.getByRole('button', { name: /save/i });
    await saveButton.click();

    // Verify URL validation error
    await expect(page.getByText(/must be a valid/i)).toBeVisible({ timeout: 5000 });
  });

  test('data grid displays column headers for RSS sources', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('a[href="#/rss-sources"]');
    await page.waitForURL(/admin#\/rss-sources/, { timeout: 10000 });

    // Wait for page to load
    await page.waitForTimeout(2000);

    // Check that column headers are visible (or the page loaded)
    // React Admin shows headers in the toolbar area even when empty
    await expect(page.locator('th').filter({ hasText: 'Name' }).or(
      page.getByText(/No RSS Sources found/i)
    )).toBeVisible({ timeout: 5000 });

    // Verify expected column order: ID, Name, Health, Category, Last Fetched, Frequency, New, Fails, Last Error, Active, Feed URL, Edit
    const headers = await page.locator('th').allTextContents();
    // Filter to non-empty headers (skip checkbox columns, etc.)
    const visibleHeaders = headers.map(h => h.trim()).filter(h => h.length > 0);
    const expectedOrder = ['ID', 'Name', 'Health', 'Category', 'Last Fetched', 'Frequency', 'New', 'Fails', 'Last Error', 'Active', 'Feed URL'];
    // Check that expected headers appear in the correct relative order
    let lastIndex = -1;
    for (const expected of expectedOrder) {
      const idx = visibleHeaders.findIndex(h => h.includes(expected));
      if (idx !== -1) {
        expect(idx).toBeGreaterThan(lastIndex);
        lastIndex = idx;
      }
    }
  });

  test('admin can navigate to Users list', async ({ page }) => {
    // Navigate to Users
    await page.click('a[href="#/users"]');
    await page.waitForURL(/admin#\/users/, { timeout: 10000 });

    // Verify we're on Users page - heading should be visible
    await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible({ timeout: 10000 });
  });

  test('user list page loads successfully', async ({ page }) => {
    // Navigate to Users
    await page.click('a[href="#/users"]');
    await page.waitForURL(/admin#\/users/, { timeout: 10000 });

    // Wait for page to load
    await page.waitForTimeout(2000);

    // Page should show either table or empty state
    const table = page.locator('table');
    const emptyState = page.getByText(/No Users found/i);

    await expect(table.or(emptyState)).toBeVisible({ timeout: 10000 });
  });

  test('user list has email filter', async ({ page }) => {
    // Navigate to Users
    await page.click('a[href="#/users"]');
    await page.waitForURL(/admin#\/users/, { timeout: 10000 });

    // Wait for page to load
    await page.waitForTimeout(2000);

    // The email filter should be always visible (alwaysOn: true)
    const emailFilter = page.locator('input[name="email"]');
    await expect(emailFilter).toBeVisible({ timeout: 5000 });
  });

  test('admin can use email filter', async ({ page }) => {
    // Navigate to Users
    await page.click('a[href="#/users"]');
    await page.waitForURL(/admin#\/users/, { timeout: 10000 });

    // Wait for page to load
    await page.waitForTimeout(2000);

    // The email filter should be always visible (alwaysOn: true)
    const emailFilter = page.locator('input[name="email"]');
    await expect(emailFilter).toBeVisible({ timeout: 5000 });

    // Type a search term
    await emailFilter.fill('admin');

    // Wait for filtered results
    await page.waitForTimeout(1000);

    // Page should still be responsive
    await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible();
  });

  test('admin dashboard shows navigation menu', async ({ page }) => {
    // Verify sidebar navigation items
    await expect(page.locator('a[href="#/rss-sources"]')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('a[href="#/casters"]')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('a[href="#/users"]')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('a[href="#/podcasts"]')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('a[href="#/episodes"]')).toBeVisible({ timeout: 5000 });
  });

  test('admin can navigate to Podcasts list', async ({ page }) => {
    // Navigate to Podcasts
    await page.click('a[href="#/podcasts"]');
    await page.waitForURL(/admin#\/podcasts/, { timeout: 10000 });

    // Verify we're on Podcasts page
    await expect(page.getByRole('heading', { name: /Podcasts/i })).toBeVisible({ timeout: 10000 });
  });

  test('admin can navigate to Episodes list', async ({ page }) => {
    // Navigate to Episodes
    await page.click('a[href="#/episodes"]');
    await page.waitForURL(/admin#\/episodes/, { timeout: 10000 });

    // Verify we're on Episodes page
    await expect(page.getByRole('heading', { name: /Episodes/i })).toBeVisible({ timeout: 10000 });
  });

  test('admin can navigate to Casters list', async ({ page }) => {
    // Navigate to Casters
    await page.click('a[href="#/casters"]');
    await page.waitForURL(/admin#\/casters/, { timeout: 10000 });

    // Verify we're on Casters page
    await expect(page.getByRole('heading', { name: /Casters/i })).toBeVisible({ timeout: 10000 });
  });

  test('admin can navigate to LLM Configurations', async ({ page }) => {
    // Navigate to LLM Configs
    await page.click('a[href="#/llm-configs"]');
    await page.waitForURL(/admin#\/llm-configs/, { timeout: 10000 });

    // Verify we're on LLM Configurations page
    await expect(page.getByRole('heading', { name: /LLM Configurations/i })).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Admin Access Control', () => {
  test('non-admin user cannot access admin panel', async ({ page, login, db }) => {
    // Create and login as regular (non-admin) user
    const email = `user-access-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'free', role: 'user' });
    await login(email, password);

    // Try to access admin panel
    await page.goto('/admin');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(3000);

    // Verify redirect to signin or access denied
    // React Admin's authProvider rejects non-admin users and redirects to login
    const currentUrl = page.url();
    const isNotOnAdminDashboard =
      currentUrl.includes('/auth/signin') ||
      currentUrl.includes('/auth/signout') ||
      !currentUrl.includes('/admin#/');

    expect(isNotOnAdminDashboard).toBe(true);
  });
});
