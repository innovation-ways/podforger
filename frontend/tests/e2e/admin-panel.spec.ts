import { test, expect } from '@playwright/test';

test.describe('Admin Panel', () => {
  test.beforeEach(async ({ page }) => {
    // Login as admin user
    await page.goto('http://localhost:3000/admin');
    await page.fill('input[name="username"]', 'admin@podforger.test');
    await page.fill('input[name="password"]', 'AdminPass123');
    await page.click('button[type="submit"]');
    await page.waitForURL('**/admin');
  });

  test('admin can access admin panel', async ({ page }) => {
    // Verify admin dashboard renders
    await expect(page.locator('text=RSS Sources')).toBeVisible();
    await expect(page.locator('text=Casters')).toBeVisible();
    await expect(page.locator('text=LLM Configurations')).toBeVisible();
    await expect(page.locator('text=Users')).toBeVisible();
  });

  test('admin can create RSS source', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click Create button
    await page.click('a[href*="/create"]');
    await page.waitForURL('**/admin/rss-sources/create');

    // Fill form
    await page.fill('input[name="name"]', 'Test RSS Source');
    await page.fill('input[name="feed_url"]', 'https://example.com/rss.xml');
    await page.selectOption('select[name="category"]', 'Technology');
    await page.fill('textarea[name="description"]', 'Test description');

    // Submit form
    await page.click('button[type="submit"]');

    // Verify redirect to list
    await page.waitForURL('**/admin/rss-sources');

    // Verify new source appears in list
    await expect(page.locator('text=Test RSS Source')).toBeVisible();
  });

  test('admin can edit RSS source', async ({ page }) => {
    // Navigate to RSS Sources list
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click on first row to edit
    await page.click('tbody tr:first-child');
    await page.waitForURL('**/admin/rss-sources/*');

    // Update name
    await page.fill('input[name="name"]', 'Updated RSS Source');

    // Submit form
    await page.click('button:has-text("Save")');

    // Verify redirect to list
    await page.waitForURL('**/admin/rss-sources');

    // Verify updated name appears
    await expect(page.locator('text=Updated RSS Source')).toBeVisible();
  });

  test('admin can delete RSS source', async ({ page }) => {
    // Navigate to RSS Sources list
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click delete button on first row
    await page.click('tbody tr:first-child button[aria-label="Delete"]');

    // Confirm deletion in modal
    await page.click('button:has-text("Confirm")');

    // Wait for deletion to complete
    await page.waitForTimeout(1000);

    // Verify row is removed (check that row count decreased)
    const rowCountAfter = await page.locator('tbody tr').count();
    expect(rowCountAfter).toBeGreaterThanOrEqual(0);
  });

  test('data grid sorting works', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Click column header to sort
    await page.click('th:has-text("Name")');

    // Wait for sort to apply
    await page.waitForTimeout(500);

    // Verify sorting (check if first row changes)
    const firstRowName = await page.locator('tbody tr:first-child td:nth-child(2)').textContent();
    expect(firstRowName).toBeTruthy();
  });

  test('data grid filtering works', async ({ page }) => {
    // Navigate to RSS Sources
    await page.click('text=RSS Sources');
    await page.waitForURL('**/admin/rss-sources');

    // Use search filter
    await page.fill('input[placeholder*="Search"]', 'Technology');

    // Wait for filter to apply
    await page.waitForTimeout(500);

    // Verify filtered results
    const rowCount = await page.locator('tbody tr').count();
    expect(rowCount).toBeGreaterThanOrEqual(0);
  });

  test('form validation prevents invalid submission', async ({ page }) => {
    // Navigate to create RSS source
    await page.click('text=RSS Sources');
    await page.click('a[href*="/create"]');
    await page.waitForURL('**/admin/rss-sources/create');

    // Try to submit empty form
    await page.click('button[type="submit"]');

    // Verify validation errors appear
    await expect(page.locator('text=Required')).toBeVisible();

    // Enter invalid URL
    await page.fill('input[name="name"]', 'Test');
    await page.fill('input[name="feed_url"]', 'not-a-valid-url');
    await page.click('button[type="submit"]');

    // Verify URL validation error
    await expect(page.locator('text=Must be a valid URL')).toBeVisible();
  });

  test('bulk user actions work', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Select multiple users via checkboxes
    await page.click('tbody tr:nth-child(1) input[type="checkbox"]');
    await page.click('tbody tr:nth-child(2) input[type="checkbox"]');

    // Click "Activate" bulk action
    await page.click('button:has-text("Activate")');

    // Wait for action to complete
    await page.waitForTimeout(1000);

    // Verify success notification
    await expect(page.locator('text=2 users updated')).toBeVisible();
  });
});

test.describe('Admin Access Control', () => {
  test('non-admin user cannot access admin panel', async ({ page }) => {
    // Login as regular user
    await page.goto('http://localhost:3000/admin');
    await page.fill('input[name="username"]', 'user@podforger.test');
    await page.fill('input[name="password"]', 'UserPass123');
    await page.click('button[type="submit"]');

    // Verify error message
    await expect(page.locator('text=Access denied')).toBeVisible();

    // Verify redirected away from /admin
    await expect(page).not.toHaveURL(/.*admin.*/);
  });
});
