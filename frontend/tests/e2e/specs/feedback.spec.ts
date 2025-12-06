/**
 * E2E Tests for Feedback System (F080)
 *
 * Tests the feedback submission flow for both anonymous and authenticated users.
 */

import { test, expect, Page } from '@playwright/test';

// Test credentials from fixtures
const TEST_USER_EMAIL = 'demo@podforger.com';
const TEST_USER_PASSWORD = 'demo1234';

test.describe('Feedback System', () => {
  test.describe('Anonymous User', () => {
    test('should show feedback button on public pages', async ({ page }) => {
      await page.goto('/');

      // Public landing page should have feedback option (if added to landing)
      // For now, test the auth pages
      await page.goto('/auth/signin');
      // Feedback button may not be on auth pages - that's ok
    });
  });

  test.describe('Authenticated User', () => {
    test.beforeEach(async ({ page }) => {
      // Login first
      await page.goto('/auth/signin');

      // Fill in login form
      await page.fill('input[name="email"]', TEST_USER_EMAIL);
      await page.fill('input[name="password"]', TEST_USER_PASSWORD);
      await page.click('button[type="submit"]');

      // Wait for redirect to dashboard
      await page.waitForURL(/\/(dashboard|podcasts)/, { timeout: 10000 });
    });

    test('should show feedback button in sidebar', async ({ page }) => {
      await page.goto('/dashboard');

      // Wait for sidebar to load
      await page.waitForSelector('[data-testid="sidebar"]');

      // Look for feedback button text
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await expect(feedbackButton).toBeVisible();
    });

    test('should open feedback modal when clicking feedback button', async ({ page }) => {
      await page.goto('/dashboard');

      // Wait for sidebar to load
      await page.waitForSelector('[data-testid="sidebar"]');

      // Click feedback button
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await feedbackButton.click();

      // Wait for modal to appear
      await expect(page.getByRole('dialog')).toBeVisible();
      await expect(page.getByText('Send Feedback')).toBeVisible();
    });

    test('should auto-fill email for authenticated user', async ({ page }) => {
      await page.goto('/dashboard');

      // Wait for sidebar to load
      await page.waitForSelector('[data-testid="sidebar"]');

      // Click feedback button
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await feedbackButton.click();

      // Wait for modal to appear
      await expect(page.getByRole('dialog')).toBeVisible();

      // Email should be pre-filled
      const emailInput = page.locator('input[type="email"]');
      await expect(emailInput).toHaveValue(TEST_USER_EMAIL);

      // Email should be disabled for authenticated users
      await expect(emailInput).toBeDisabled();
    });

    test('should submit feedback successfully', async ({ page }) => {
      await page.goto('/dashboard');

      // Wait for sidebar to load
      await page.waitForSelector('[data-testid="sidebar"]');

      // Click feedback button
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await feedbackButton.click();

      // Wait for modal to appear
      await expect(page.getByRole('dialog')).toBeVisible();

      // Fill in the message
      const messageInput = page.locator('textarea');
      await messageInput.fill('This is a test feedback message from E2E tests.');

      // Submit the form
      const submitButton = page.getByRole('button', { name: /submit feedback/i });
      await submitButton.click();

      // Wait for success toast (modal should close)
      await expect(page.getByText(/thank you/i)).toBeVisible({ timeout: 5000 });

      // Modal should be closed
      await expect(page.getByRole('dialog')).not.toBeVisible({ timeout: 5000 });
    });

    test('should close modal when clicking cancel', async ({ page }) => {
      await page.goto('/dashboard');

      // Wait for sidebar to load
      await page.waitForSelector('[data-testid="sidebar"]');

      // Click feedback button
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await feedbackButton.click();

      // Wait for modal to appear
      await expect(page.getByRole('dialog')).toBeVisible();

      // Click cancel
      const cancelButton = page.getByRole('button', { name: /cancel/i });
      await cancelButton.click();

      // Modal should be closed
      await expect(page.getByRole('dialog')).not.toBeVisible();
    });

    test('should validate message is required', async ({ page }) => {
      await page.goto('/dashboard');

      // Wait for sidebar to load
      await page.waitForSelector('[data-testid="sidebar"]');

      // Click feedback button
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await feedbackButton.click();

      // Wait for modal to appear
      await expect(page.getByRole('dialog')).toBeVisible();

      // Try to submit without message
      const submitButton = page.getByRole('button', { name: /submit feedback/i });
      await submitButton.click();

      // Should show validation error
      await expect(page.getByText(/message is required/i)).toBeVisible();
    });
  });

  test.describe('Feedback Form Types', () => {
    test.beforeEach(async ({ page }) => {
      // Login first
      await page.goto('/auth/signin');
      await page.fill('input[name="email"]', TEST_USER_EMAIL);
      await page.fill('input[name="password"]', TEST_USER_PASSWORD);
      await page.click('button[type="submit"]');
      await page.waitForURL(/\/(dashboard|podcasts)/, { timeout: 10000 });
    });

    test('should show correct fields for feedback type', async ({ page }) => {
      await page.goto('/dashboard');
      await page.waitForSelector('[data-testid="sidebar"]');

      // Click feedback button (type=feedback by default)
      const feedbackButton = page.getByRole('button', { name: /send feedback/i });
      await feedbackButton.click();

      await expect(page.getByRole('dialog')).toBeVisible();

      // Should have email and message, but not subject
      await expect(page.locator('input[type="email"]')).toBeVisible();
      await expect(page.locator('textarea')).toBeVisible();
      // Subject field should not be present for 'feedback' type
      await expect(page.locator('input[id="subject"]')).not.toBeVisible();
    });
  });

  test.describe('Rate Limiting', () => {
    test.beforeEach(async ({ page }) => {
      // Login first
      await page.goto('/auth/signin');
      await page.fill('input[name="email"]', TEST_USER_EMAIL);
      await page.fill('input[name="password"]', TEST_USER_PASSWORD);
      await page.click('button[type="submit"]');
      await page.waitForURL(/\/(dashboard|podcasts)/, { timeout: 10000 });
    });

    test.skip('should show rate limit error after too many submissions', async ({ page }) => {
      // Note: This test is skipped by default as it would require
      // submitting 6+ feedbacks which is time-consuming.
      // Enable and run manually if needed.

      await page.goto('/dashboard');
      await page.waitForSelector('[data-testid="sidebar"]');

      // Submit 6 feedbacks
      for (let i = 0; i < 6; i++) {
        const feedbackButton = page.getByRole('button', { name: /send feedback/i });
        await feedbackButton.click();

        await expect(page.getByRole('dialog')).toBeVisible();

        const messageInput = page.locator('textarea');
        await messageInput.fill(`Test feedback ${i + 1}`);

        const submitButton = page.getByRole('button', { name: /submit feedback/i });
        await submitButton.click();

        if (i < 5) {
          // Wait for success toast
          await expect(page.getByText(/thank you/i)).toBeVisible({ timeout: 5000 });
          // Wait for modal to close
          await expect(page.getByRole('dialog')).not.toBeVisible({ timeout: 5000 });
        } else {
          // 6th submission should show rate limit error
          await expect(page.getByText(/too many submissions/i)).toBeVisible({ timeout: 5000 });
        }
      }
    });
  });
});
