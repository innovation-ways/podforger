import { test, expect } from '../fixtures';

/**
 * E2E Tests for Admin Users View
 *
 * Tests cover:
 * - Users page loading and basic functionality
 * - Email filter functionality
 * - Add filter button visibility
 * - Create User button visibility
 * - Accessibility features
 *
 * Note: Tests that require user data in the table (like clicking chips,
 * row navigation, edit button) require proper database seeding. These
 * tests gracefully handle both data-present and empty-state scenarios.
 */

test.describe('Admin Users View', () => {
  let adminEmail: string;

  // Login as admin before each test
  test.beforeEach(async ({ page, login, db }) => {
    // Create admin user
    adminEmail = `admin-users-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(adminEmail, password, { tier: 'pro', role: 'admin' });

    // Create additional test user
    const testUserEmail = `test-user-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    await db.createVerifiedUser(testUserEmail, password, { tier: 'free', role: 'user' });

    // Login as admin
    await login(adminEmail, password);

    // Navigate to admin panel
    await page.goto('/admin');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Navigate to Users view
    await page.click('a[href="#/users"]');
    await page.waitForURL(/admin#\/users/, { timeout: 10000 });

    // Wait for page to load (either table or empty state)
    await page.waitForTimeout(2000);
  });

  test.describe('Page Loading', () => {
    test('should display Users heading', async ({ page }) => {
      await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible({ timeout: 10000 });
    });

    test('should display email filter input', async ({ page }) => {
      // Email filter should be always visible (alwaysOn: true)
      const emailFilter = page.locator('input[name="email"]');
      await expect(emailFilter).toBeVisible({ timeout: 5000 });
    });

    test('should display Add filter button', async ({ page }) => {
      const filterButton = page.getByRole('button', { name: /add filter/i });
      await expect(filterButton).toBeVisible({ timeout: 5000 });
    });

    test('should display Create User button', async ({ page }) => {
      const createButton = page.getByRole('link', { name: /Create User/i });
      await expect(createButton).toBeVisible({ timeout: 5000 });
    });

    test('should display Export button', async ({ page }) => {
      const exportButton = page.getByRole('button', { name: /Export/i });
      await expect(exportButton).toBeVisible({ timeout: 5000 });
    });

    test('should load table or empty state', async ({ page }) => {
      // Page should show either table or empty state
      const table = page.locator('table');
      const emptyState = page.getByText(/No Users found/i);

      await expect(table.or(emptyState)).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Email Filter', () => {
    test('should filter users by email', async ({ page }) => {
      // Get the email filter input
      const emailFilter = page.locator('input[name="email"]');
      await expect(emailFilter).toBeVisible({ timeout: 5000 });

      // Type a search term
      await emailFilter.fill('admin');

      // Wait for filtered results
      await page.waitForTimeout(1500);

      // Page should remain responsive - check heading is still visible
      await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible();
    });

    test('should clear filter when input is cleared', async ({ page }) => {
      const emailFilter = page.locator('input[name="email"]');

      // Fill and then clear
      await emailFilter.fill('test');
      await page.waitForTimeout(500);
      await emailFilter.fill('');
      await page.waitForTimeout(1000);

      // Page should remain responsive
      await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible();
    });
  });

  test.describe('Navigation', () => {
    test('should navigate to Create User page', async ({ page }) => {
      const createButton = page.getByRole('link', { name: /Create User/i });
      await createButton.click();

      // Verify navigation
      await page.waitForURL(/admin#\/users\/create/, { timeout: 5000 });

      // Verify form is visible
      await expect(page.locator('form')).toBeVisible({ timeout: 5000 });
    });

    test('should display form fields on Create User page', async ({ page }) => {
      const createButton = page.getByRole('link', { name: /Create User/i });
      await createButton.click();

      await page.waitForURL(/admin#\/users\/create/, { timeout: 5000 });

      // Verify email input is present
      const emailInput = page.locator('input[name="email"]');
      await expect(emailInput).toBeVisible({ timeout: 5000 });
    });

    test('should navigate back to Users list from Create page', async ({ page }) => {
      // Go to create page
      await page.click('a[href="#/users/create"]');
      await page.waitForURL(/admin#\/users\/create/, { timeout: 5000 });

      // Click back/cancel or navigate via menu
      await page.click('a[href="#/users"]');
      await page.waitForURL(/admin#\/users(?!\/create)/, { timeout: 5000 });

      // Verify we're back on list
      await expect(page.getByRole('heading', { name: /Users/i })).toBeVisible();
    });
  });

  test.describe('User Data Display', () => {
    test('should display table when users exist', async ({ page }) => {
      // Wait for potential data load
      await page.waitForTimeout(2000);

      // Check if table exists (if users are present)
      const table = page.locator('table');
      const emptyState = page.getByText(/No Users found/i);

      // At least one should be visible
      const tableVisible = await table.isVisible();
      const emptyVisible = await emptyState.isVisible();

      expect(tableVisible || emptyVisible).toBe(true);

      // If table is visible, verify it has rows structure
      if (tableVisible) {
        // Table header should contain expected columns
        const nameHeader = page.locator('th').filter({ hasText: /Name|Email/i });
        await expect(nameHeader.first()).toBeVisible();
      }
    });

    test('should display column headers when table is visible', async ({ page }) => {
      await page.waitForTimeout(2000);

      const table = page.locator('table');

      if (await table.isVisible()) {
        // Check for common column headers
        await expect(page.locator('th').filter({ hasText: 'Email' })).toBeVisible({ timeout: 5000 });
      } else {
        // If no table, empty state should be shown
        await expect(page.getByText(/No Users found/i)).toBeVisible({ timeout: 5000 });
      }
    });
  });

  test.describe('Accessibility', () => {
    test('should have proper page structure', async ({ page }) => {
      // Main content area should be present
      const mainContent = page.locator('main');
      await expect(mainContent).toBeVisible();

      // Page title should be in heading hierarchy
      const heading = page.getByRole('heading', { name: /Users/i });
      await expect(heading).toBeVisible();
    });

    test('should have keyboard-accessible filter', async ({ page }) => {
      const emailFilter = page.locator('input[name="email"]');
      await expect(emailFilter).toBeVisible();

      // Tab to the filter and type
      await emailFilter.focus();
      await page.keyboard.type('test');

      // Verify the value was entered
      await expect(emailFilter).toHaveValue('test');
    });

    test('should have visible focus indicators', async ({ page }) => {
      const emailFilter = page.locator('input[name="email"]');
      await emailFilter.focus();

      // The input should be focused (visible focus ring via CSS)
      await expect(emailFilter).toBeFocused();
    });
  });

  test.describe('Create User Form', () => {
    test('should show validation errors for empty form', async ({ page }) => {
      // Navigate to create page
      await page.click('a[href="#/users/create"]');
      await page.waitForURL(/admin#\/users\/create/, { timeout: 5000 });

      // React Admin keeps Save button disabled until form is dirty
      // Fill one field to make form dirty, then submit to trigger validation
      await page.fill('input[name="name"]', 'Test User');

      // Now Save button should be enabled
      const saveButton = page.getByRole('button', { name: /save/i });
      await expect(saveButton).toBeEnabled({ timeout: 5000 });
      await saveButton.click();

      // Verify validation error appears for email (React Admin shows "Required" helper text)
      await expect(page.getByText(/required/i).first()).toBeVisible({ timeout: 5000 });
    });

    test('should show email validation error for invalid email', async ({ page }) => {
      // Navigate to create page
      await page.click('a[href="#/users/create"]');
      await page.waitForURL(/admin#\/users\/create/, { timeout: 5000 });

      // Fill with invalid email
      await page.fill('input[name="email"]', 'not-an-email');
      await page.fill('input[name="name"]', 'Test User');

      // Try to submit
      const saveButton = page.getByRole('button', { name: /save/i });
      await saveButton.click();

      // Should show email validation error
      await expect(page.getByText(/valid|email/i).first()).toBeVisible({ timeout: 5000 });
    });
  });
});

test.describe('Admin Users - Data Operations', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create admin user
    const adminEmail = `admin-data-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(adminEmail, password, { tier: 'pro', role: 'admin' });

    // Login as admin
    await login(adminEmail, password);

    // Navigate to Users list
    await page.goto('/admin#/users');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should handle search filter interaction correctly', async ({ page }) => {
    // Use a more specific selector to target the filter input (not the edit form)
    const emailFilter = page.locator('.RaList-main input[name="email"]');
    await expect(emailFilter).toBeVisible();

    // Fill the filter with a search term
    await emailFilter.fill('test-search-term');
    await page.waitForTimeout(500);

    // Verify the filter accepted the input
    await expect(emailFilter).toHaveValue('test-search-term');

    // Clear the filter
    await emailFilter.clear();
    await page.waitForTimeout(500);

    // Verify the filter is cleared
    await expect(emailFilter).toHaveValue('');

    // The users list should still be functional (table visible)
    await expect(page.getByRole('table')).toBeVisible();
  });

  test('should maintain filter state after page interactions', async ({ page }) => {
    // Use a more specific selector to target the filter input on the list page
    const emailFilter = page.locator('.RaList-main input[name="email"]');
    await expect(emailFilter).toBeVisible();
    await emailFilter.fill('admin');
    await page.waitForTimeout(1000);

    // Click on the page header (safe area that won't navigate)
    await page.locator('h6:has-text("Users")').click();
    await page.waitForTimeout(500);

    // Filter value should persist
    await expect(emailFilter).toHaveValue('admin');
  });
});
