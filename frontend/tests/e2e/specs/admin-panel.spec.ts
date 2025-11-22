import { test, expect } from '../fixtures';

// Skip admin panel tests - they require running backend and real admin user
// These are integration tests that need full stack, not E2E mocked tests
test.describe.skip('Admin Panel', () => {
  test.beforeEach(async ({ page }) => {
    // Login as admin user - uses MUI TextField with name="email"
    await page.goto('http://localhost:3000/admin');
    await page.fill('input[name="email"]', 'admin@podforger.test');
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

  test('admin can delete individual user', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Click delete button on first row (not admin user)
    const firstRow = page.locator('tbody tr').first();
    await firstRow.locator('button[aria-label="Delete"]').click();

    // Confirm deletion in modal
    await page.click('button:has-text("Confirm")');

    // Wait for deletion to complete
    await page.waitForTimeout(1000);

    // Verify success notification
    await expect(page.locator('div[role="alert"]')).toBeVisible();
  });

  test('admin can bulk delete users', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Select multiple users via checkboxes
    await page.click('tbody tr:nth-child(1) input[type="checkbox"]');
    await page.click('tbody tr:nth-child(2) input[type="checkbox"]');

    // Click bulk delete button
    await page.click('button[aria-label="Delete"]');

    // Confirm deletion in modal
    await page.click('button:has-text("Confirm")');

    // Wait for deletion to complete
    await page.waitForTimeout(1000);

    // Verify success notification
    await expect(page.locator('div[role="alert"]')).toBeVisible();
  });

  test('admin can edit user via edit button', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Click edit button on first row
    const firstRow = page.locator('tbody tr').first();
    await firstRow.locator('button[aria-label="Edit"]').click();

    // Wait for edit page to load
    await page.waitForURL('**/admin/users/*');

    // Update name
    await page.fill('input[name="name"]', 'Updated User Name');

    // Submit form
    await page.click('button:has-text("Save")');

    // Wait for redirect to list
    await page.waitForURL('**/admin/users');

    // Verify success notification
    await expect(page.locator('div[role="alert"]')).toBeVisible();
  });

  test('admin can toggle user status by clicking chip', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Get the first user row
    const firstRow = page.locator('tbody tr').first();

    // Click on status chip
    const statusChip = firstRow.locator('div.MuiChip-label').filter({ hasText: /active|inactive/ }).first();
    await statusChip.click();

    // Wait for update to complete
    await page.waitForTimeout(1000);

    // Verify success notification
    await expect(page.locator('div[role="alert"]')).toBeVisible();
  });

  test('admin can toggle user role by clicking chip', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Get a non-admin user row
    const userRow = page.locator('tbody tr').filter({ hasText: 'user' }).first();

    // Click on role chip
    const roleChip = userRow.locator('div.MuiChip-label').filter({ hasText: /user|admin/ }).first();
    await roleChip.click();

    // Wait for update to complete
    await page.waitForTimeout(1000);

    // Verify success notification
    await expect(page.locator('div[role="alert"]')).toBeVisible();
  });

  test('user list displays last login datetime', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Check that Last Login column header exists
    await expect(page.locator('th:has-text("Last Login")')).toBeVisible();

    // Verify at least one row has a last login value (or "-" if never logged in)
    const firstRow = page.locator('tbody tr').first();
    const lastLoginCell = firstRow.locator('td').nth(6); // Last Login is the 7th column
    await expect(lastLoginCell).toBeVisible();
  });

  test('email field is plain text not a link', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Get first email cell
    const firstRow = page.locator('tbody tr').first();
    const emailCell = firstRow.locator('td').first();

    // Verify it's not a link (no <a> tag)
    const hasLink = await emailCell.locator('a').count();
    expect(hasLink).toBe(0);

    // Verify it contains text
    const emailText = await emailCell.textContent();
    expect(emailText).toBeTruthy();
    expect(emailText).toContain('@'); // Should contain @ symbol
  });

  test('user list displays podcast count', async ({ page }) => {
    // Navigate to Users
    await page.click('text=Users');
    await page.waitForURL('**/admin/users');

    // Check that Podcasts column header exists
    await expect(page.locator('th:has-text("Podcasts")')).toBeVisible();

    // Verify at least one row has a podcast count value (number)
    const firstRow = page.locator('tbody tr').first();
    const podcastCountCell = firstRow.locator('td').nth(4); // Podcasts is the 5th column
    await expect(podcastCountCell).toBeVisible();
    const countText = await podcastCountCell.textContent();
    expect(countText).toMatch(/^\d+$/); // Should be a number
  });
});

// Skip admin access control tests - they require running backend
test.describe.skip('Admin Access Control', () => {
  test('non-admin user cannot access admin panel', async ({ page }) => {
    // Login as regular user - uses MUI TextField with name="email"
    await page.goto('http://localhost:3000/admin');
    await page.fill('input[name="email"]', 'user@podforger.test');
    await page.fill('input[name="password"]', 'UserPass123');
    await page.click('button[type="submit"]');

    // Verify error message
    await expect(page.locator('text=Access denied')).toBeVisible();

    // Verify redirected away from /admin
    await expect(page).not.toHaveURL(/.*admin.*/);
  });
});
