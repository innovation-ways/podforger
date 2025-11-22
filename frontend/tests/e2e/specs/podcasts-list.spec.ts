/**
 * Playwright E2E Tests for Podcast List Page (DD-F004)
 * 🔴 RED Phase: Writing tests FIRST before implementation
 *
 * Test Coverage: 8 tests
 * - Page header and navigation
 * - Grid display
 * - Status filtering
 * - Card click navigation
 * - Empty state
 * - Loading state
 * - Status badges
 */

import { test, expect } from '../fixtures';

// Helper function to login as test user
async function loginAsTestUser(page: any) {
  await page.goto('/login');
  await page.getByTestId('email-input').fill('test@example.com');
  await page.getByTestId('password-input').fill('password123');
  await page.getByTestId('login-button').click();
  await page.waitForURL('/dashboard');
}

test.describe.skip('Podcast List Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await loginAsTestUser(page);

    // Navigate to podcasts page
    await page.goto('/podcasts');
  });

  test('should display podcast list page header', async ({ page }) => {
    // Verify header content
    await expect(page.locator('h1')).toHaveText('My Podcasts');

    // Verify create button exists
    const createButton = page.locator('[data-testid="create-podcast-button"]');
    await expect(createButton).toBeVisible();
    await expect(createButton).toContainText('Create Podcast');
  });

  test('should display podcasts in card grid', async ({ page }) => {
    // Verify grid container exists
    const grid = page.locator('[data-testid="podcast-grid"]');
    await expect(grid).toBeVisible();

    // Verify podcast cards are displayed
    const cards = page.locator('[data-testid="podcast-card"]');
    const count = await cards.count();
    expect(count).toBeGreaterThanOrEqual(1); // At least one podcast

    // Verify card content (first card)
    const firstCard = cards.first();
    await expect(firstCard.locator('[data-testid="podcast-title"]')).toBeVisible();
    await expect(firstCard.locator('[data-testid="podcast-description"]')).toBeVisible();
    await expect(firstCard.locator('[data-testid="episode-count"]')).toBeVisible();
  });

  test('should filter podcasts by status', async ({ page }) => {
    // Verify filter tabs exist
    const filterTabs = page.locator('[data-testid="podcasts-filter-tabs"]');
    await expect(filterTabs).toBeVisible();

    // Default: All podcasts visible
    const allCards = page.locator('[data-testid="podcast-card"]');
    const allCount = await allCards.count();
    expect(allCount).toBeGreaterThan(0);

    // Filter: Active only
    await page.click('[data-testid="podcasts-filter-tabs"] button:has-text("Active")');
    await page.waitForTimeout(300); // Wait for filter to apply

    // Verify active podcasts shown (no archived badge visible)
    const activeCards = page.locator('[data-testid="podcast-card"]');
    const activeCount = await activeCards.count();
    expect(activeCount).toBeGreaterThan(0);

    // Filter: Archived only
    await page.click('[data-testid="podcasts-filter-tabs"] button:has-text("Archived")');
    await page.waitForTimeout(300);

    // Verify archived badge visible on cards
    const archivedCards = page.locator('[data-testid="podcast-card"]');
    if (await archivedCards.count() > 0) {
      const firstArchivedCard = archivedCards.first();
      await expect(firstArchivedCard.locator('[data-testid="status-badge"]')).toContainText('Archived');
    }
  });

  test('should navigate to podcast detail on card click', async ({ page }) => {
    // Click first podcast card
    const firstCard = page.locator('[data-testid="podcast-card"]').first();
    await firstCard.click();

    // Verify navigation to detail page
    await page.waitForURL(/\/podcasts\/\d+/);

    // Verify detail page loaded
    await expect(page.locator('[data-testid="podcast-detail-header"]')).toBeVisible();
  });

  test('should show empty state when no podcasts', async ({ page }) => {
    // Mock empty API response
    await page.route('**/api/v1/podcasts*', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    });

    // Reload page to trigger empty state
    await page.reload();
    await page.waitForLoadState('networkidle');

    // Verify empty state displayed
    const emptyState = page.locator('[data-testid="no-podcasts-empty-state"]');
    await expect(emptyState).toBeVisible();
    await expect(emptyState).toContainText('No podcasts yet');
    await expect(emptyState).toContainText('Create your first podcast');

    // Verify create button in empty state
    const createButton = emptyState.locator('button:has-text("Create Your First Podcast")');
    await expect(createButton).toBeVisible();
  });

  test('should navigate to create wizard from empty state', async ({ page }) => {
    // Setup empty state
    await page.route('**/api/v1/podcasts*', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([]),
      });
    });

    await page.reload();
    await page.waitForLoadState('networkidle');

    // Click create button in empty state
    const createButton = page.locator('[data-testid="no-podcasts-empty-state"] button');
    await createButton.click();

    // Verify navigation to wizard
    await page.waitForURL('/podcasts/new');
    await expect(page.locator('[data-testid="create-podcast-wizard"]')).toBeVisible();
  });

  test('should show loading state', async ({ page }) => {
    // Delay API response to trigger loading state
    await page.route('**/api/v1/podcasts*', async route => {
      await new Promise(resolve => setTimeout(resolve, 1000));
      route.continue();
    });

    // Navigate to trigger loading
    await page.goto('/podcasts');

    // Check for loading skeleton
    const skeleton = page.locator('[data-testid="skeleton-podcast-grid"]');
    await expect(skeleton).toBeVisible();

    // Wait for actual content to load
    await page.waitForLoadState('networkidle');

    // Verify skeleton is replaced with grid
    await expect(skeleton).not.toBeVisible();
    await expect(page.locator('[data-testid="podcast-grid"]')).toBeVisible();
  });

  test('should display podcast status badges correctly', async ({ page }) => {
    // Filter for archived podcasts
    await page.click('[data-testid="podcasts-filter-tabs"] button:has-text("Archived")');
    await page.waitForTimeout(300);

    // Verify archived badge visible
    const archivedCards = page.locator('[data-testid="podcast-card"]');
    if (await archivedCards.count() > 0) {
      const badge = archivedCards.first().locator('[data-testid="status-badge"]');
      await expect(badge).toBeVisible();
      await expect(badge).toContainText('Archived');
    }

    // Filter for active podcasts
    await page.click('[data-testid="podcasts-filter-tabs"] button:has-text("Active")');
    await page.waitForTimeout(300);

    // Active podcasts typically don't show status badge (it's the default)
    const activeCards = page.locator('[data-testid="podcast-card"]');
    if (await activeCards.count() > 0) {
      // Active badge should not be shown (or be hidden)
      const badge = activeCards.first().locator('[data-testid="status-badge"]');
      const badgeCount = await badge.count();
      expect(badgeCount).toBe(0); // No badge for active podcasts
    }
  });
});
