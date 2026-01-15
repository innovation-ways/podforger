/**
 * E2E Tests for Admin Feedback Management
 *
 * Tests the admin feedback management functionality, specifically the PATCH
 * update operation that was fixed to use PATCH instead of PUT.
 *
 * Issue: Admin feedback management was returning "Method Not Allowed" (405)
 * because frontend was using PUT but backend only supports PATCH.
 */

import { test, expect } from '../fixtures';

test.describe('Admin Feedback Management', () => {
  test.describe('Feedback Status Update', () => {
    test.beforeEach(async ({ page, login, db }) => {
      // Create admin user dynamically
      const email = `admin-feedback-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });

      // Create some feedback submissions for testing
      await db.createFeedbackSubmission({
        email: 'user1@example.com',
        feedbackType: 'feedback',
        message: 'This is test feedback 1',
        subject: 'Test Feedback 1',
        status: 'new',
      });
      await db.createFeedbackSubmission({
        email: 'user2@example.com',
        feedbackType: 'issue',
        message: 'This is test feedback 2',
        subject: 'Test Issue Report',
        status: 'new',
      });
      await db.createFeedbackSubmission({
        email: 'user3@example.com',
        feedbackType: 'feature',
        message: 'This is test feedback 3',
        subject: 'Feature Request',
        status: 'in_review',
      });

      // Login as admin user
      await login(email, password);
    });

    test('should update feedback status successfully using PATCH', async ({ page }) => {
      // Navigate to admin feedback page
      await page.goto('/admin#/feedback');
      await page.waitForLoadState('networkidle');

      // Wait for feedback list to load
      await expect(page.getByRole('table')).toBeVisible({ timeout: 10000 });

      // Find a feedback item with "New" status to ensure we can change it
      const feedbackRow = page
        .getByRole('row')
        .filter({ has: page.getByText('New').first() })
        .first();
      await expect(feedbackRow).toBeVisible({ timeout: 5000 });
      await feedbackRow.click();

      // Wait for the show page to load
      await expect(page.getByRole('heading', { name: /Feedback Details/i })).toBeVisible({
        timeout: 5000,
      });

      // Click Edit button
      const editButton = page.getByRole('link', { name: /Edit/i });
      await expect(editButton).toBeVisible({ timeout: 5000 });
      await editButton.click();

      // Wait for edit form to load
      await expect(page.getByRole('heading', { name: /Edit Feedback/i })).toBeVisible({
        timeout: 5000,
      });

      // Change the status using the combobox
      const statusCombobox = page.getByRole('combobox', { name: /Status/i });
      await expect(statusCombobox).toBeVisible({ timeout: 5000 });
      await statusCombobox.click();

      // Select "In Review" status (different from "New")
      const inReviewOption = page.getByRole('option', { name: 'In Review' });
      await expect(inReviewOption).toBeVisible({ timeout: 5000 });
      await inReviewOption.click();

      // Verify the Save button is enabled (should be enabled since status changed)
      const saveButton = page.getByRole('button', { name: /Save/i });
      await expect(saveButton).toBeEnabled({ timeout: 5000 });

      // Click Save and expect no errors
      await saveButton.click();

      // Verify success - should redirect to list with success message
      await expect(page.getByText(/Element updated/i)).toBeVisible({ timeout: 5000 });
    });

    test('should update feedback status and admin notes', async ({ page }) => {
      // Navigate to admin feedback page
      await page.goto('/admin#/feedback');
      await page.waitForLoadState('networkidle');

      // Wait for feedback list to load
      await expect(page.getByRole('table')).toBeVisible({ timeout: 10000 });

      // Find a feedback item with "New" status and click on it
      const feedbackRow = page
        .getByRole('row')
        .filter({ has: page.getByText('New').first() })
        .first();
      const hasFeedbackRow = await feedbackRow.isVisible().catch(() => false);

      if (hasFeedbackRow) {
        await feedbackRow.click();

        // Wait for the show page to load
        await expect(page.getByRole('heading', { name: /Feedback Details/i })).toBeVisible({
          timeout: 5000,
        });

        // Click Edit button
        const editButton = page.getByRole('link', { name: /Edit/i });
        await editButton.click();

        // Wait for edit form to load
        await expect(page.getByRole('heading', { name: /Edit Feedback/i })).toBeVisible({
          timeout: 5000,
        });

        // Change the status
        const statusCombobox = page.getByRole('combobox', { name: /Status/i });
        await statusCombobox.click();

        const respondedOption = page.getByRole('option', { name: 'Responded' });
        await respondedOption.click();

        // Add admin notes
        const notesField = page.getByRole('textbox', { name: /Admin Notes/i });
        await notesField.fill('E2E test: Verified PATCH update works correctly');

        // Save changes
        const saveButton = page.getByRole('button', { name: /Save/i });
        await expect(saveButton).toBeEnabled({ timeout: 5000 });
        await saveButton.click();

        // Verify success
        await expect(page.getByText(/Element updated/i)).toBeVisible({ timeout: 5000 });
      }
    });

    test('should NOT get Method Not Allowed error when updating feedback', async ({ page }) => {
      // This test specifically verifies the fix for the 405 Method Not Allowed error

      // Navigate to admin feedback page
      await page.goto('/admin#/feedback');
      await page.waitForLoadState('networkidle');

      // Wait for feedback list to load
      await expect(page.getByRole('table')).toBeVisible({ timeout: 10000 });

      // Find a feedback item and click on it
      const feedbackRow = page.getByRole('row').filter({ hasText: '@' }).first();
      const hasFeedbackRow = await feedbackRow.isVisible().catch(() => false);

      if (hasFeedbackRow) {
        await feedbackRow.click();

        // Click Edit button
        const editButton = page.getByRole('link', { name: /Edit/i });
        await expect(editButton).toBeVisible({ timeout: 5000 });
        await editButton.click();

        // Change the status
        const statusCombobox = page.getByRole('combobox', { name: /Status/i });
        await expect(statusCombobox).toBeVisible({ timeout: 5000 });
        await statusCombobox.click();

        // Select any different status
        const resolvedOption = page.getByRole('option', { name: 'Resolved' });
        await expect(resolvedOption).toBeVisible({ timeout: 5000 });
        await resolvedOption.click();

        // Listen for network errors
        let methodNotAllowedError = false;
        page.on('response', (response) => {
          if (response.status() === 405) {
            methodNotAllowedError = true;
          }
        });

        // Save changes
        const saveButton = page.getByRole('button', { name: /Save/i });
        await saveButton.click();

        // Wait for response
        await page.waitForTimeout(2000);

        // Verify NO 405 error occurred
        expect(methodNotAllowedError).toBe(false);

        // Verify success message appears (not an error)
        const hasSuccessMessage = await page.getByText(/Element updated/i).isVisible();
        const hasErrorMessage = await page.getByText(/Method Not Allowed/i).isVisible();

        expect(hasSuccessMessage).toBe(true);
        expect(hasErrorMessage).toBe(false);
      }
    });
  });

  test.describe('Feedback List', () => {
    test.beforeEach(async ({ page, login, db }) => {
      // Create admin user dynamically
      const email = `admin-feedback-list-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      await db.createVerifiedUser(email, password, { tier: 'pro', role: 'admin' });

      // Create some feedback submissions for testing
      await db.createFeedbackSubmission({
        email: 'listuser1@example.com',
        feedbackType: 'feedback',
        message: 'List test feedback 1',
        subject: 'List Test 1',
        status: 'new',
      });
      await db.createFeedbackSubmission({
        email: 'listuser2@example.com',
        feedbackType: 'contact',
        message: 'List test feedback 2',
        subject: 'Contact Request',
        status: 'new',
      });

      // Login as admin user
      await login(email, password);
    });

    test('should display feedback list with correct columns', async ({ page }) => {
      await page.goto('/admin#/feedback');
      await page.waitForLoadState('networkidle');

      // Verify table headers
      await expect(page.getByRole('table')).toBeVisible({ timeout: 10000 });
      await expect(page.getByRole('columnheader', { name: /ID/i })).toBeVisible();
      await expect(page.getByRole('columnheader', { name: /Email/i })).toBeVisible();
      await expect(page.getByRole('columnheader', { name: /Type/i })).toBeVisible();
      await expect(page.getByRole('columnheader', { name: /Status/i })).toBeVisible();
    });

    test('should navigate to feedback detail', async ({ page }) => {
      await page.goto('/admin#/feedback');
      await page.waitForLoadState('networkidle');

      // Wait for feedback list to load
      await expect(page.getByRole('table')).toBeVisible({ timeout: 10000 });

      // Click on a feedback item
      const feedbackRow = page.getByRole('row').filter({ hasText: '@' }).first();
      const hasFeedbackRow = await feedbackRow.isVisible().catch(() => false);

      if (hasFeedbackRow) {
        await feedbackRow.click();

        // Verify we're on the detail page
        await expect(page.getByRole('heading', { name: /Feedback Details/i })).toBeVisible({
          timeout: 5000,
        });
      }
    });
  });
});
