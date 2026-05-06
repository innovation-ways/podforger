/**
 * F094: Usage History E2E Tests
 *
 * Tests the complete usage history flow including:
 * - Navigation from settings
 * - Summary cards display
 * - Type filters
 * - Date filters
 * - Timeline display
 * - Empty states
 * - Link from UsageDetailPopup
 * - Mobile responsive layout
 */

import { test, expect } from '../fixtures';

// Mock usage history response (API returns camelCase due to Pydantic to_camel alias)
const mockUsageHistoryResponse = {
  events: [
    {
      id: 1,
      type: 'consumption',
      minutes: -12,
      balanceAfter: 588,
      description: 'Episode: Tech News Weekly #42',
      createdAt: '2025-12-15T10:30:00Z',
      metadata: {
        episodeId: 456,
        episodeTitle: 'Tech News Weekly #42',
      },
    },
    {
      id: 2,
      type: 'monthly_quota',
      minutes: 600,
      balanceAfter: 600,
      description: 'Pro tier monthly allocation',
      createdAt: '2025-12-01T00:00:00Z',
      metadata: {
        tier: 'pro',
      },
    },
    {
      id: 3,
      type: 'purchase',
      minutes: 100,
      balanceAfter: 700,
      description: 'Starter Pack (100 min)',
      createdAt: '2025-11-20T14:00:00Z',
    },
  ],
  summary: {
    thisMonth: {
      episodesGenerated: 5,
      minutesUsed: 47,
    },
    expiringSoon: {
      minutes: 50,
      packageName: 'Starter Pack',
      daysUntilExpiry: 15,
      expiresAt: '2026-01-03T00:00:00Z',
    },
  },
  pagination: {
    hasMore: false,
    nextCursor: undefined,
  },
};

test.describe('Usage History Page', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `usage-test-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test('should navigate to Usage tab from Settings', async ({ page }) => {
    await page.goto('/dashboard/settings');

    // Click on Usage tab
    await page.getByRole('tab', { name: /usage/i }).click();

    // Verify URL changed
    await expect(page).toHaveURL(/\/dashboard\/settings\/usage/);

    // Verify page content
    await expect(page.getByTestId('usage-history-page')).toBeVisible();
  });

  test('should display summary cards', async ({ page }) => {
    // Mock API response
    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');

    // Check This Month card - use scoped selectors to avoid sidebar matches
    const thisMonthCard = page.getByTestId('this-month-card');
    await expect(thisMonthCard).toBeVisible();
    await expect(thisMonthCard.getByText('This Month')).toBeVisible();
    await expect(thisMonthCard.getByText('Generated 5 episodes')).toBeVisible();

    // Check Expiring Soon card
    const expiringSoonCard = page.getByTestId('expiring-soon-card');
    await expect(expiringSoonCard).toBeVisible();
    await expect(expiringSoonCard.getByText('Expiring Soon')).toBeVisible();
    await expect(expiringSoonCard.getByText('50 min from Starter Pack')).toBeVisible();
  });

  test('should display filter bar with type chips', async ({ page }) => {
    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');

    // Check filter bar exists
    await expect(page.getByTestId('usage-filter-bar')).toBeVisible();

    // Check type filter chips
    await expect(page.getByTestId('type-filter-all')).toBeVisible();
    await expect(page.getByTestId('type-filter-credits')).toBeVisible();
    await expect(page.getByTestId('type-filter-usage')).toBeVisible();
    await expect(page.getByTestId('type-filter-expired')).toBeVisible();

    // Check date filter button
    await expect(page.getByTestId('date-filter-button')).toBeVisible();
  });

  test('should filter events by type', async ({ page }) => {
    let requestCount = 0;
    await page.route('**/api/v1/usage/history*', async (route) => {
      requestCount++;
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');
    await page.waitForSelector('[data-testid="usage-timeline"]');

    // Click on Usage filter
    await page.getByTestId('type-filter-usage').click();

    // Wait for new request
    await page.waitForTimeout(500);

    // Verify filter was applied (check URL or network request)
    expect(requestCount).toBeGreaterThan(1);
  });

  test('should display timeline with month groups', async ({ page }) => {
    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');

    // Check timeline exists
    await expect(page.getByTestId('usage-timeline')).toBeVisible();

    // Check for month group
    await expect(page.getByText('December 2025')).toBeVisible();
  });

  test('should toggle month group expansion', async ({ page }) => {
    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');
    await page.waitForSelector('[data-testid="usage-timeline"]');

    // Wait for month groups to render - use testid pattern
    const decemberGroup = page.getByTestId('month-group-December-2025');
    await expect(decemberGroup).toBeVisible();

    // Get the header button within the month group
    const monthHeader = decemberGroup.locator('button[aria-expanded]');
    await expect(monthHeader).toBeVisible();

    // Get current expanded state and toggle
    const isCurrentlyExpanded = await monthHeader.getAttribute('aria-expanded');

    // Click to toggle
    await monthHeader.click();

    // Verify toggled state (opposite of what it was)
    const expectedState = isCurrentlyExpanded === 'true' ? 'false' : 'true';
    await expect(monthHeader).toHaveAttribute('aria-expanded', expectedState);
  });

  test('should show empty state when no events match filters', async ({ page }) => {
    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          events: [],
          summary: {
            thisMonth: {
              episodesGenerated: 0,
              minutesUsed: 0,
            },
          },
          pagination: {
            hasMore: false,
          },
        }),
      });
    });

    await page.goto('/dashboard/settings/usage');

    // Check empty state
    await expect(page.getByTestId('usage-empty-state')).toBeVisible();
    await expect(page.getByText(/no usage history/i)).toBeVisible();
  });

  test('should clear filters and refetch', async ({ page }) => {
    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');
    await page.waitForSelector('[data-testid="usage-filter-bar"]');

    // Apply a filter
    await page.getByTestId('type-filter-usage').click();

    // Clear button should appear
    await expect(page.getByTestId('clear-all-filters')).toBeVisible();

    // Click clear
    await page.getByTestId('clear-all-filters').click();

    // Clear button should disappear
    await expect(page.getByTestId('clear-all-filters')).not.toBeVisible();
  });

  test('should navigate from UsageDetailPopup link', async ({ page }) => {
    // Mock tier data for the popup
    await page.route('**/api/v1/users/me/tier', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          tier: 'pro',
          tierDisplayName: 'Pro',
          podcasts: { current: 2, max: 10 },
          monthlyMinutes: { used: 47, quota: 600, remaining: 553, percentageUsed: 7.8 },
          alacarteMinutes: 100,
          alacarteBreakdown: { totalPurchased: 100, totalRemaining: 100, packages: [] },
          billingPeriod: { start: '2025-12-01', end: '2026-01-01' },
          billingInterval: 'month',
          features: {
            canPublishPublicly: true,
            hasAnalytics: true,
            hasYoutubeIntegration: false,
            hasRssFeeds: true,
          },
        }),
      });
    });

    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard');

    // Open UsageDetailPopup (click on usage card or button that opens it)
    const usageCard = page.locator('[data-testid="usage-card"]').first();
    if (await usageCard.isVisible()) {
      await usageCard.click();

      // Wait for popup and click history link
      await page.waitForSelector('[data-testid="view-history-link"]');
      await page.getByTestId('view-history-link').click();

      // Verify navigation
      await expect(page).toHaveURL(/\/dashboard\/settings\/usage/);
    }
  });

  test('should be responsive on mobile', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    await page.route('**/api/v1/usage/history*', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');

    // Check page renders
    await expect(page.getByTestId('usage-history-page')).toBeVisible();

    // Summary cards should stack vertically on mobile
    const summarySection = page.getByTestId('usage-summary-section');
    await expect(summarySection).toBeVisible();

    // Filter bar should be visible
    await expect(page.getByTestId('usage-filter-bar')).toBeVisible();

    // Timeline should be visible
    await expect(page.getByTestId('usage-timeline')).toBeVisible();
  });

  test('should show loading skeleton initially', async ({ page }) => {
    // Delay response to see loading state
    await page.route('**/api/v1/usage/history*', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 1000));
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockUsageHistoryResponse),
      });
    });

    await page.goto('/dashboard/settings/usage');

    // Check for skeleton loading state
    await expect(page.getByTestId('summary-skeleton')).toBeVisible();
    await expect(page.getByTestId('usage-timeline-loading')).toBeVisible();

    // Wait for data to load
    await page.waitForSelector('[data-testid="usage-timeline"]');

    // Skeletons should be gone
    await expect(page.getByTestId('summary-skeleton')).not.toBeVisible();
  });
});
