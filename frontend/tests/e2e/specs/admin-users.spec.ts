import { test, expect } from '../fixtures';

/**
 * E2E Tests for Admin Users View
 *
 * Tests cover:
 * - Role field with confirmation dialog
 * - Status field with confirmation dialog
 * - Edit button navigation and functionality
 *
 * NOTE: These tests require a running backend with admin user
 * They are integration tests, not E2E mocked tests
 */

// Test credentials
const ADMIN_EMAIL = 'test_smg_2@test.com';
const ADMIN_PASSWORD = 'Test.123.smg.456';

// Skip admin users tests - they require running backend and real admin user
test.describe.skip('Admin Users View', () => {
  // Login before each test
  test.beforeEach(async ({ page }) => {
    // Navigate to admin login
    await page.goto('http://localhost:3000/admin');

    // Wait for login page to load
    await page.waitForSelector('input[name="email"]', { timeout: 10000 });

    // Fill in credentials
    await page.fill('input[name="email"]', ADMIN_EMAIL);
    await page.fill('input[name="password"]', ADMIN_PASSWORD);

    // Click login button
    await page.click('button[type="submit"]');

    // Wait for dashboard to load
    await page.waitForURL(/.*admin/, { timeout: 10000 });

    // Navigate to Users view
    await page.click('text=Users');
    await page.waitForURL(/.*admin#\/users/, { timeout: 5000 });

    // Wait for users table to load
    await page.waitForSelector('table', { timeout: 10000 });
  });

  test.describe('Role Field', () => {
    test('should show confirmation dialog when clicking role', async ({ page }) => {
      // Find a user row with role "user"
      const userRoleButton = page.locator('button:has-text("user")').first();
      await userRoleButton.waitFor({ state: 'visible' });

      // Click the role button
      await userRoleButton.click();

      // Verify confirmation dialog appears
      await expect(page.locator('dialog')).toBeVisible();
      await expect(page.locator('h2:has-text("Change User Role")')).toBeVisible();
      await expect(page.locator('text=Are you sure you want to change')).toBeVisible();
    });

    test('should cancel role change when clicking No', async ({ page }) => {
      // Find a user row with role "user" and get the email
      const firstRow = page.locator('table tbody tr').first();
      const email = await firstRow.locator('td').nth(1).textContent();
      const originalRole = await firstRow.locator('button[role="button"]').nth(0).textContent();

      // Click the role button
      await firstRow.locator('button[role="button"]').nth(0).click();

      // Wait for dialog and click No
      await page.waitForSelector('dialog');
      await page.click('button:has-text("No")');

      // Verify dialog is closed
      await expect(page.locator('dialog')).not.toBeVisible();

      // Verify role hasn't changed
      const currentRole = await firstRow.locator('button[role="button"]').nth(0).textContent();
      expect(currentRole).toBe(originalRole);
    });

    test('should change role when clicking Yes', async ({ page }) => {
      // Find a user row with role "user"
      const firstUserRow = page.locator('table tbody tr').filter({ hasText: 'user' }).first();
      await firstUserRow.waitFor({ state: 'visible' });

      // Click the role button
      const roleButton = firstUserRow.locator('button:has-text("user")').first();
      await roleButton.click();

      // Wait for dialog and click Yes
      await page.waitForSelector('dialog');
      await page.click('button:has-text("Yes")');

      // Wait for success notification
      await expect(page.locator('text=User role changed to admin')).toBeVisible({ timeout: 5000 });

      // Verify role has changed to admin
      await expect(firstUserRow.locator('button:has-text("admin")')).toBeVisible();
    });
  });

  test.describe('Status Field', () => {
    test('should show confirmation dialog when clicking status', async ({ page }) => {
      // Find a user row with status "active"
      const activeStatusButton = page.locator('button:has-text("active")').first();
      await activeStatusButton.waitFor({ state: 'visible' });

      // Click the status button
      await activeStatusButton.click();

      // Verify confirmation dialog appears
      await expect(page.locator('dialog')).toBeVisible();
      await expect(page.locator('h2:has-text("Change User Status")')).toBeVisible();
      await expect(page.locator('text=Are you sure you want to')).toBeVisible();
    });

    test('should cancel status change when clicking No', async ({ page }) => {
      // Find a user row with status "active"
      const firstRow = page.locator('table tbody tr').first();
      const originalStatus = await firstRow.locator('button[role="button"]').nth(1).textContent();

      // Click the status button
      await firstRow.locator('button[role="button"]').nth(1).click();

      // Wait for dialog and click No
      await page.waitForSelector('dialog');
      await page.click('button:has-text("No")');

      // Verify dialog is closed
      await expect(page.locator('dialog')).not.toBeVisible();

      // Verify status hasn't changed
      const currentStatus = await firstRow.locator('button[role="button"]').nth(1).textContent();
      expect(currentStatus).toBe(originalStatus);
    });

    test('should change status when clicking Yes', async ({ page }) => {
      // Find a user row with status "active" (not the logged-in user)
      const activeRow = page.locator('table tbody tr').filter({ hasText: 'active' }).nth(1);
      await activeRow.waitFor({ state: 'visible' });

      // Click the status button
      const statusButton = activeRow.locator('button:has-text("active")').first();
      await statusButton.click();

      // Wait for dialog and click Yes
      await page.waitForSelector('dialog');
      await page.click('button:has-text("Yes")');

      // Wait for success notification
      await expect(page.locator('text=User deactivated')).toBeVisible({ timeout: 5000 });

      // Verify status has changed to inactive
      await expect(activeRow.locator('button:has-text("inactive")')).toBeVisible();
    });
  });

  test.describe('Edit Button', () => {
    test('should navigate to edit page when clicking Edit', async ({ page }) => {
      // Find the first Edit link
      const editLink = page.locator('a:has-text("Edit")').first();
      await editLink.waitFor({ state: 'visible' });

      // Get the user ID from the href
      const href = await editLink.getAttribute('href');
      const userId = href?.split('/').pop();

      // Click the Edit link
      await editLink.click();

      // Verify navigation to edit page
      await page.waitForURL(new RegExp(`admin#/users/${userId}`), { timeout: 5000 });

      // Verify edit form is visible
      await expect(page.locator('form')).toBeVisible();
      await expect(page.locator('input[name="email"]')).toBeVisible();
      await expect(page.locator('input[name="name"]')).toBeVisible();
    });

    test('should display user data in edit form', async ({ page }) => {
      // Get user data from the list
      const firstRow = page.locator('table tbody tr').first();
      const email = await firstRow.locator('td').nth(1).textContent();

      // Click Edit
      const editLink = firstRow.locator('a:has-text("Edit")');
      await editLink.click();

      // Wait for edit form
      await page.waitForSelector('form');

      // Verify email is displayed (and disabled)
      const emailInput = page.locator('input[name="email"]');
      await expect(emailInput).toHaveValue(email || '');
      await expect(emailInput).toBeDisabled();
    });

    test('should update user when submitting edit form', async ({ page }) => {
      // Click Edit on first user
      const firstRow = page.locator('table tbody tr').first();
      await firstRow.locator('a:has-text("Edit")').click();

      // Wait for edit form
      await page.waitForSelector('form');

      // Change the name
      const nameInput = page.locator('input[name="name"]');
      await nameInput.fill('Updated Test User');

      // Submit the form
      await page.click('button[type="submit"]');

      // Wait for success notification
      await expect(page.locator('text=Element updated')).toBeVisible({ timeout: 5000 });

      // Navigate back to list
      await page.goBack();
      await page.waitForURL(/.*admin#\/users/, { timeout: 5000 });

      // Verify the name was updated in the list
      await expect(page.locator('td:has-text("Updated Test User")')).toBeVisible();
    });
  });

  test.describe('Row Click Navigation', () => {
    test('should navigate to edit page when clicking on row (except actions)', async ({ page }) => {
      // Click on the email cell of the first row
      const firstRow = page.locator('table tbody tr').first();
      const emailCell = firstRow.locator('td').nth(1);

      // Get user ID before clicking
      const editLink = firstRow.locator('a:has-text("Edit")');
      const href = await editLink.getAttribute('href');
      const userId = href?.split('/').pop();

      // Click the email cell
      await emailCell.click();

      // Verify navigation to edit page
      await page.waitForURL(new RegExp(`admin#/users/${userId}`), { timeout: 5000 });

      // Verify edit form is visible
      await expect(page.locator('form')).toBeVisible();
    });
  });

  test.describe('Search and Filter', () => {
    test('should filter users by search query', async ({ page }) => {
      // Type in search box
      const searchInput = page.locator('input[placeholder="Search"]');
      await searchInput.fill('test_smg_2');

      // Wait for filtered results
      await page.waitForTimeout(1000);

      // Verify only matching users are shown
      const rows = page.locator('table tbody tr');
      const count = await rows.count();
      expect(count).toBeGreaterThan(0);

      // Verify the visible row contains the search term
      const firstRowEmail = await rows.first().locator('td').nth(1).textContent();
      expect(firstRowEmail?.toLowerCase()).toContain('test_smg_2');
    });

    test('should filter users by role', async ({ page }) => {
      // Click Add filter button
      await page.click('button:has-text("Add filter")');

      // Select role filter
      await page.click('text=Role');

      // Select admin role
      await page.selectOption('select[name="role"]', 'admin');

      // Wait for filtered results
      await page.waitForTimeout(1000);

      // Verify only admin users are shown
      const roleButtons = page.locator('button:has-text("admin")');
      const count = await roleButtons.count();
      expect(count).toBeGreaterThan(0);
    });

    test('should filter users by status', async ({ page }) => {
      // Click Add filter button
      await page.click('button:has-text("Add filter")');

      // Select status filter
      await page.click('text=Status');

      // Select active status
      await page.selectOption('select[name="status"]', 'active');

      // Wait for filtered results
      await page.waitForTimeout(1000);

      // Verify only active users are shown
      const statusButtons = page.locator('button:has-text("active")');
      const count = await statusButtons.count();
      expect(count).toBeGreaterThan(0);
    });
  });

  test.describe('Accessibility', () => {
    test('should have proper ARIA labels', async ({ page }) => {
      // Verify Edit buttons have proper labels
      const editButtons = page.locator('a[aria-label="Edit"]');
      expect(await editButtons.count()).toBeGreaterThan(0);

      // Verify Delete buttons have proper labels
      const deleteButtons = page.locator('button[aria-label="Delete"]');
      expect(await deleteButtons.count()).toBeGreaterThan(0);
    });

    test('should be keyboard navigable', async ({ page }) => {
      // Focus on the first role button
      const firstRoleButton = page.locator('button:has-text("user")').first();
      await firstRoleButton.focus();

      // Verify it's focused
      await expect(firstRoleButton).toBeFocused();

      // Press Enter to open dialog
      await page.keyboard.press('Enter');

      // Verify dialog is open
      await expect(page.locator('dialog')).toBeVisible();

      // Press Escape to close
      await page.keyboard.press('Escape');

      // Verify dialog is closed
      await expect(page.locator('dialog')).not.toBeVisible();
    });
  });
});
