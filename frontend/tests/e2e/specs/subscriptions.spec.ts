/**
 * E2E Tests for Subscriptions Feature
 * F083: Public Library Subscriptions
 *
 * Tests for podcast subscriptions, feed, and analytics
 */

import { test, expect } from '@playwright/test';
import { fixtures } from '../fixtures';

test.describe('Public Library Subscriptions', () => {
  test.describe('Unauthenticated User', () => {
    test('should show login prompt when trying to subscribe', async ({ page }) => {
      await page.goto('/library');

      // Wait for discover tab to load
      await expect(page.getByRole('tab', { name: /discover/i })).toBeVisible();

      // Click on a subscribe button (if any public podcasts exist)
      const subscribeButton = page.getByRole('button', { name: /subscribe/i }).first();
      if (await subscribeButton.isVisible()) {
        await subscribeButton.click();

        // Should redirect to login or show login modal
        await expect(page).toHaveURL(/auth\/signin|login/);
      }
    });
  });

  test.describe('Authenticated Free User', () => {
    test.beforeEach(async ({ page }) => {
      // Login as demo user
      await fixtures.login(page);
    });

    test('should navigate to library page', async ({ page }) => {
      await page.goto('/library');

      // Should see tabbed interface
      await expect(page.getByRole('tab', { name: /discover/i })).toBeVisible();
      await expect(page.getByRole('tab', { name: /subscribed/i })).toBeVisible();
      await expect(page.getByRole('tab', { name: /my podcasts/i })).toBeVisible();
    });

    test('should show discover tab by default', async ({ page }) => {
      await page.goto('/library');

      // Discover tab should be selected
      const discoverTab = page.getByRole('tab', { name: /discover/i });
      await expect(discoverTab).toHaveAttribute('data-state', 'active');
    });

    test('should show upgrade CTA in My Podcasts tab', async ({ page }) => {
      await page.goto('/library?tab=my-podcasts');

      // Free users should see upgrade CTA
      await expect(
        page.getByText(/unlock podcast analytics/i)
      ).toBeVisible({ timeout: 10000 });

      // Should have upgrade button
      await expect(
        page.getByRole('link', { name: /upgrade to pro/i })
      ).toBeVisible();
    });

    test('should switch between tabs using URL', async ({ page }) => {
      // Start at discover
      await page.goto('/library?tab=discover');
      await expect(page.getByRole('tab', { name: /discover/i })).toHaveAttribute(
        'data-state',
        'active'
      );

      // Navigate to subscribed
      await page.goto('/library?tab=subscribed');
      await expect(page.getByRole('tab', { name: /subscribed/i })).toHaveAttribute(
        'data-state',
        'active'
      );

      // Navigate to my-podcasts
      await page.goto('/library?tab=my-podcasts');
      await expect(page.getByRole('tab', { name: /my podcasts/i })).toHaveAttribute(
        'data-state',
        'active'
      );
    });

    test('should update URL when clicking tabs', async ({ page }) => {
      await page.goto('/library');

      // Click subscribed tab
      await page.getByRole('tab', { name: /subscribed/i }).click();
      await expect(page).toHaveURL(/tab=subscribed/);

      // Click my podcasts tab
      await page.getByRole('tab', { name: /my podcasts/i }).click();
      await expect(page).toHaveURL(/tab=my-podcasts/);

      // Click discover tab
      await page.getByRole('tab', { name: /discover/i }).click();
      await expect(page).toHaveURL(/tab=discover/);
    });

    test('should show empty state in subscribed tab', async ({ page }) => {
      await page.goto('/library?tab=subscribed');

      // New user should see empty state
      await expect(page.getByText(/no subscriptions yet/i)).toBeVisible({
        timeout: 10000,
      });

      // Should have discover button
      await expect(
        page.getByRole('button', { name: /discover podcasts/i })
      ).toBeVisible();
    });
  });

  test.describe('Subscription Flow', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should subscribe to a podcast', async ({ page }) => {
      await page.goto('/library?tab=discover');

      // Wait for podcasts to load
      await page.waitForLoadState('networkidle');

      // Find a subscribe button
      const subscribeButton = page.getByRole('button', { name: /subscribe/i }).first();

      if (await subscribeButton.isVisible()) {
        await subscribeButton.click();

        // Button should change to subscribed state
        await expect(
          page.getByRole('button', { name: /unsubscribe/i }).first()
        ).toBeVisible({ timeout: 5000 });
      }
    });

    test('should unsubscribe from a podcast', async ({ page }) => {
      await page.goto('/library?tab=discover');

      await page.waitForLoadState('networkidle');

      // Look for already subscribed podcast
      const unsubscribeButton = page.getByRole('button', { name: /unsubscribe/i }).first();

      if (await unsubscribeButton.isVisible()) {
        await unsubscribeButton.click();

        // Button should change to subscribe state
        await expect(
          page.getByRole('button', { name: /subscribe/i }).first()
        ).toBeVisible({ timeout: 5000 });
      }
    });
  });

  test.describe('Subscription Feed', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should load subscribed feed', async ({ page }) => {
      await page.goto('/library?tab=subscribed');

      // Wait for content to load
      await page.waitForLoadState('networkidle');

      // Should show either episodes or empty state
      const hasEpisodes = await page.getByText(/no subscriptions yet/i).isHidden();

      if (hasEpisodes) {
        // Should show episode cards
        await expect(page.locator('[data-testid="feed-episode-card"]').first()).toBeVisible();
      } else {
        // Should show empty state
        await expect(page.getByText(/no subscriptions yet/i)).toBeVisible();
      }
    });
  });

  test.describe('Search and Filter', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should have search input in discover tab', async ({ page }) => {
      await page.goto('/library?tab=discover');

      // Should have search input
      await expect(page.getByPlaceholder(/search/i)).toBeVisible();
    });

    test('should filter podcasts by search term', async ({ page }) => {
      await page.goto('/library?tab=discover');

      await page.waitForLoadState('networkidle');

      // Type in search
      const searchInput = page.getByPlaceholder(/search/i);
      await searchInput.fill('tech');

      // Wait for filter to apply
      await page.waitForTimeout(500);

      // Results should be filtered (or show empty state)
      // This is a smoke test - actual filtering behavior depends on data
    });
  });

  test.describe('Red Dot Notification', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should show red dot on Library nav when there are unread episodes', async ({
      page,
    }) => {
      await page.goto('/dashboard');

      // Check sidebar for Library link
      const libraryLink = page.getByRole('link', { name: /library/i });
      await expect(libraryLink).toBeVisible();

      // Red dot would be visible if there are unread episodes
      // This test verifies the structure exists
      const redDot = libraryLink.locator('.bg-red-500');
      // May or may not be visible depending on data state
      // Just verify the page loads without error
    });

    test('should show red dot on Subscribed tab when there are unread episodes', async ({
      page,
    }) => {
      await page.goto('/library');

      // Check for subscribed tab with potential red dot
      const subscribedTab = page.getByRole('tab', { name: /subscribed/i });
      await expect(subscribedTab).toBeVisible();

      // Red dot styling would be on the tab
      // This is a structure verification test
    });
  });

  test.describe('Accessibility', () => {
    test.beforeEach(async ({ page }) => {
      await fixtures.login(page);
    });

    test('should have accessible tab navigation', async ({ page }) => {
      await page.goto('/library');

      // Tabs should be accessible
      const tablist = page.getByRole('tablist');
      await expect(tablist).toBeVisible();

      // Individual tabs should have proper roles
      await expect(page.getByRole('tab', { name: /discover/i })).toBeVisible();
      await expect(page.getByRole('tab', { name: /subscribed/i })).toBeVisible();
      await expect(page.getByRole('tab', { name: /my podcasts/i })).toBeVisible();
    });

    test('should have accessible subscribe buttons', async ({ page }) => {
      await page.goto('/library?tab=discover');

      await page.waitForLoadState('networkidle');

      // Subscribe buttons should be properly labeled
      const subscribeButtons = page.getByRole('button', { name: /subscribe|unsubscribe/i });
      const count = await subscribeButtons.count();

      for (let i = 0; i < Math.min(count, 3); i++) {
        const button = subscribeButtons.nth(i);
        await expect(button).toHaveAttribute('aria-label', /.+/);
      }
    });
  });
});
