/**
 * E2E test for Task Queue page rendering
 *
 * This test ensures that the Task Queue page loads without
 * the "Cannot read properties of null (reading 'control')" error
 * that was caused by unused React Admin input component imports.
 *
 * Issue: Task Queue page was throwing form context error
 * Fix: Removed unused imports (SelectInput, TextInput, DateInput)
 */

import { test, expect } from '../fixtures';

test.describe('Task Queue Page Rendering', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as admin user
    const email = `admin-taskqueue-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });
    await login(email, password);
  });

  test('should load Task Queue page without form context errors', async ({ page }) => {
    // Navigate to the admin task queue page
    await page.goto('/admin#/task-queue');

    // Wait for the page to load
    await page.waitForLoadState('networkidle');

    // Wait for React Admin to fully initialize
    await page.waitForTimeout(2000);

    // Check that the page title is present
    const heading = page.getByRole('heading', { name: /Task Queue/i });
    await expect(heading).toBeVisible({ timeout: 15000 });

    // Verify no error boundary is shown
    const errorMessage = page.getByText(/Cannot read properties of null/i);
    await expect(errorMessage).not.toBeVisible();

    // Verify no "Something went wrong" error
    const somethingWrong = page.getByText(/Something went wrong/i);
    await expect(somethingWrong).not.toBeVisible();

    // Check that the main content area is rendered
    const mainContent = page.locator('main');
    await expect(mainContent).toBeVisible();

    // Verify the export button is present (part of the toolbar)
    const exportButton = page.getByRole('button', { name: /Export/i });
    await expect(exportButton).toBeVisible({ timeout: 10000 });
  });

  test('should display empty state when no tasks exist', async ({ page }) => {
    // Navigate to the admin task queue page
    await page.goto('/admin#/task-queue');

    // Wait for the page to load
    await page.waitForLoadState('networkidle');

    // Wait for React Admin to fully initialize
    await page.waitForTimeout(2000);

    // Check for the empty state message - React Admin shows "No Task Queue found" or similar
    // when the list is empty. Use .first() to handle multiple matches (e.g., snackbar notifications)
    const emptyState = page.getByText(/No Task Queue found/i).first();
    await expect(emptyState).toBeVisible({ timeout: 15000 });
  });

  test('should not throw console errors related to form context', async ({ page }) => {
    const consoleErrors: string[] = [];

    // Listen for console errors
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    // Navigate to the admin task queue page
    await page.goto('/admin#/task-queue');

    // Wait for the page to load
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(3000); // Give time for any errors to appear

    // Check that there are no form context errors
    const formContextErrors = consoleErrors.filter(error =>
      error.includes("Cannot read properties of null (reading 'control')") ||
      error.includes('useController')
    );

    expect(formContextErrors).toHaveLength(0);
  });
});
