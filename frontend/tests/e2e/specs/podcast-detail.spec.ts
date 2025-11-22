/**
 * E2E tests for Podcast Detail Page (DD-F004 Phase 7)
 * Testing podcast detail display and actions
 */

import { test, expect } from '@playwright/test';

test.describe.skip('Podcast Detail Page', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to podcast detail page (using mock podcast ID 1)
    await page.goto('/podcasts/1');
  });

  test('displays podcast title, description, and cover image', async ({ page }) => {
    // Wait for page to load
    await page.waitForSelector('[data-testid="podcast-detail-page"]');

    // Check title
    await expect(page.locator('[data-testid="podcast-title"]')).toHaveText('Tech News Daily');

    // Check description
    await expect(page.locator('[data-testid="podcast-description"]')).toHaveText(
      'Your daily dose of technology news and AI updates'
    );

    // Check cover image exists
    const coverImage = page.locator('[data-testid="podcast-cover-image"]');
    await expect(coverImage).toBeVisible();
    await expect(coverImage).toHaveAttribute('alt', 'Tech News Daily');
  });

  test('displays status badge for active podcast', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-detail-page"]');

    const statusBadge = page.locator('[data-testid="status-badge"]');
    await expect(statusBadge).toBeVisible();
    await expect(statusBadge).toContainText('Active');
  });

  test('displays status badge for archived podcast', async ({ page }) => {
    // Navigate to archived podcast
    await page.goto('/podcasts/3');
    await page.waitForSelector('[data-testid="podcast-detail-page"]');

    const statusBadge = page.locator('[data-testid="status-badge"]');
    await expect(statusBadge).toBeVisible();
    await expect(statusBadge).toContainText('Archived');
  });

  test('displays host and guest casters', async ({ page }) => {
    await page.waitForSelector('[data-testid="casters-display"]');

    // Check host caster
    const hostSection = page.locator('[data-testid="host-caster"]');
    await expect(hostSection).toBeVisible();
    await expect(hostSection).toContainText('Alex Thompson');
    await expect(hostSection).toContainText('Host');

    // Check guest casters
    const guestSection = page.locator('[data-testid="guest-casters"]');
    await expect(guestSection).toBeVisible();
    await expect(guestSection).toContainText('Sarah Martinez');
    await expect(guestSection).toContainText('David Chen');
  });

  test('displays selected content areas as badges', async ({ page }) => {
    await page.waitForSelector('[data-testid="content-areas-display"]');

    const contentAreas = page.locator('[data-testid="content-area-badge"]');
    await expect(contentAreas).toHaveCount(2);
    await expect(contentAreas.nth(0)).toContainText('Tech & AI');
    await expect(contentAreas.nth(1)).toContainText('Finance & Investing');
  });

  test('displays episode configuration details', async ({ page }) => {
    await page.waitForSelector('[data-testid="configuration-display"]');

    const configSection = page.locator('[data-testid="configuration-display"]');

    // Check target duration
    await expect(configSection).toContainText('20 minutes');

    // Check frequency
    await expect(configSection).toContainText('Daily');

    // Check schedule time
    await expect(configSection).toContainText('09:00');

    // Check segment mix
    await expect(configSection).toContainText('Intro');
    await expect(configSection).toContainText('News');
    await expect(configSection).toContainText('Topics');
    await expect(configSection).toContainText('Outro');
  });

  test('displays episode statistics', async ({ page }) => {
    await page.waitForSelector('[data-testid="episode-statistics"]');

    const statsSection = page.locator('[data-testid="episode-statistics"]');

    // Check all statistics
    await expect(statsSection).toContainText('45'); // total
    await expect(statsSection).toContainText('42'); // published
    await expect(statsSection).toContainText('2'); // draft
    await expect(statsSection).toContainText('1'); // generating
  });

  test('Edit Podcast button navigates to edit page', async ({ page }) => {
    await page.waitForSelector('[data-testid="edit-podcast-button"]');

    await page.click('[data-testid="edit-podcast-button"]');

    // Should navigate to edit page
    await expect(page).toHaveURL('/podcasts/1/edit');
  });

  test('Archive button shows confirmation dialog', async ({ page }) => {
    await page.waitForSelector('[data-testid="archive-podcast-button"]');

    await page.click('[data-testid="archive-podcast-button"]');

    // Confirmation dialog should appear
    const dialog = page.locator('[data-testid="confirmation-dialog"]');
    await expect(dialog).toBeVisible();
    await expect(dialog).toContainText('Archive Podcast');
    await expect(dialog).toContainText('Are you sure you want to archive this podcast?');

    // Should have confirm and cancel buttons
    await expect(page.locator('[data-testid="confirm-button"]')).toBeVisible();
    await expect(page.locator('[data-testid="cancel-button"]')).toBeVisible();
  });

  test('Archive confirmation archives podcast and shows success toast', async ({ page }) => {
    await page.waitForSelector('[data-testid="archive-podcast-button"]');

    await page.click('[data-testid="archive-podcast-button"]');
    await page.click('[data-testid="confirm-button"]');

    // Should show success toast
    await expect(page.locator('.sonner-toast')).toContainText('Podcast archived successfully');

    // Status badge should update to archived
    await expect(page.locator('[data-testid="status-badge"]')).toContainText('Archived');

    // Archive button should change to Activate button
    await expect(page.locator('[data-testid="activate-podcast-button"]')).toBeVisible();
  });

  test('Activate button activates podcast without confirmation dialog', async ({ page }) => {
    // Navigate to archived podcast
    await page.goto('/podcasts/3');
    await page.waitForSelector('[data-testid="activate-podcast-button"]');

    // Click activate (should not show dialog)
    await page.click('[data-testid="activate-podcast-button"]');

    // Should show success toast immediately
    await expect(page.locator('.sonner-toast')).toContainText('Podcast reactivated successfully');

    // Status badge should update to active
    await expect(page.locator('[data-testid="status-badge"]')).toContainText('Active');

    // Activate button should change to Archive button
    await expect(page.locator('[data-testid="archive-podcast-button"]')).toBeVisible();
  });

  test('Delete button shows confirmation dialog with warning', async ({ page }) => {
    await page.waitForSelector('[data-testid="delete-podcast-button"]');

    await page.click('[data-testid="delete-podcast-button"]');

    // Confirmation dialog should appear
    const dialog = page.locator('[data-testid="confirmation-dialog"]');
    await expect(dialog).toBeVisible();
    await expect(dialog).toContainText('Delete Podcast');
    await expect(dialog).toContainText('permanently delete');
  });

  test('Delete confirmation deletes podcast and redirects to list', async ({ page }) => {
    await page.waitForSelector('[data-testid="delete-podcast-button"]');

    await page.click('[data-testid="delete-podcast-button"]');
    await page.click('[data-testid="confirm-button"]');

    // Should show success toast
    await expect(page.locator('.sonner-toast')).toContainText('Podcast deleted successfully');

    // Should redirect to podcasts list
    await expect(page).toHaveURL('/podcasts');
  });

  test('View Episodes button navigates to episodes page', async ({ page }) => {
    await page.waitForSelector('[data-testid="view-episodes-button"]');

    await page.click('[data-testid="view-episodes-button"]');

    // Should navigate to episodes page (with filter)
    // Actual URL will depend on implementation, could be /episodes?podcast=1
    await expect(page.url()).toContain('/episodes');
  });

  test('shows loading state with skeleton', async ({ page }) => {
    // Intercept API call to delay response
    await page.route('**/api/v1/f004/podcasts/1', async route => {
      await new Promise(resolve => setTimeout(resolve, 2000));
      await route.continue();
    });

    await page.goto('/podcasts/1');

    // Should show skeleton while loading
    await expect(page.locator('[data-testid="podcast-detail-skeleton"]')).toBeVisible();
  });

  test('shows error state when podcast not found', async ({ page }) => {
    // Navigate to non-existent podcast
    await page.goto('/podcasts/99999');

    // Should show error message
    await expect(page.locator('[data-testid="error-message"]')).toBeVisible();
    await expect(page.locator('[data-testid="error-message"]')).toContainText('Podcast not found');
  });

  test('handles 404 for non-existent podcast', async ({ page }) => {
    await page.goto('/podcasts/99999');

    // Should show error state, not crash
    await expect(page.locator('[data-testid="error-message"]')).toBeVisible();

    // Should offer navigation back to list
    const backButton = page.locator('[data-testid="back-to-list-button"]');
    await expect(backButton).toBeVisible();
    await backButton.click();
    await expect(page).toHaveURL('/podcasts');
  });

  test('is responsive on mobile', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/podcasts/1');
    await page.waitForSelector('[data-testid="podcast-detail-page"]');

    // Layout should adapt to mobile (stacked layout)
    const header = page.locator('[data-testid="podcast-detail-header"]');
    await expect(header).toBeVisible();

    // Action buttons should be visible and stacked
    await expect(page.locator('[data-testid="edit-podcast-button"]')).toBeVisible();
    await expect(page.locator('[data-testid="archive-podcast-button"]')).toBeVisible();
  });

  test('supports keyboard navigation', async ({ page }) => {
    await page.waitForSelector('[data-testid="podcast-detail-page"]');

    // Tab to Edit button
    await page.keyboard.press('Tab');
    await expect(page.locator('[data-testid="edit-podcast-button"]')).toBeFocused();

    // Tab to Archive button
    await page.keyboard.press('Tab');
    await expect(page.locator('[data-testid="archive-podcast-button"]')).toBeFocused();

    // Tab to Delete button
    await page.keyboard.press('Tab');
    await expect(page.locator('[data-testid="delete-podcast-button"]')).toBeFocused();

    // Enter should trigger delete
    await page.keyboard.press('Enter');
    await expect(page.locator('[data-testid="confirmation-dialog"]')).toBeVisible();
  });
});
