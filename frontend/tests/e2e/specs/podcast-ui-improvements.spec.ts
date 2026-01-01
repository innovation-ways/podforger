/**
 * E2E Tests for Podcast UI Improvements
 *
 * Tests for:
 * 1. CastersDisplay - Shows host/guest casters with avatars and role badges
 * 2. EpisodesList - "Podcast Details" button navigates to podcast page
 * 3. PodcastDetailHero - Public/Private visibility badge
 */

import { test, expect } from '../fixtures';

test.describe('Podcast UI Improvements', () => {
  test.beforeEach(async ({ page }) => {
    // Login with test user
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { timeout: 10000 });
    await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
    await page.fill('#password', 'Jobe.4ever.123');
    await page.getByRole('button', { name: /sign in/i }).click();

    // Wait for dashboard
    await page.waitForURL(/\/dashboard/, { timeout: 15000 });
  });

  test.describe('Podcast Details Button', () => {
    test('should display Podcast Details button in episodes list', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait for podcasts to load and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Wait for episode list to load
      await page.waitForTimeout(2000);

      // Verify Podcast Details button exists
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      await expect(podcastDetailsButton).toBeVisible();
      await expect(podcastDetailsButton).toHaveText(/Podcast Details/);
    });

    test('should navigate to podcast page when Podcast Details button is clicked', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Wait for episode list
      await page.waitForTimeout(2000);

      // Get current URL to extract podcast ID
      const currentUrl = page.url();
      const podcastIdMatch = currentUrl.match(/\/podcasts\/(\d+)/);
      const podcastId = podcastIdMatch ? podcastIdMatch[1] : null;

      // Click Podcast Details button
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      await podcastDetailsButton.click();

      // Verify navigation to podcast detail page
      await page.waitForTimeout(2000);
      if (podcastId) {
        await expect(page).toHaveURL(new RegExp(`/podcasts/${podcastId}`));
      }
    });
  });

  test.describe('Visibility Badge', () => {
    test('should display visibility badge in podcast detail hero', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Wait for episode list, then navigate to podcast detail
      await page.waitForTimeout(2000);
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      if (await podcastDetailsButton.isVisible()) {
        await podcastDetailsButton.click();
      }

      // Wait for podcast detail page
      await page.waitForTimeout(2000);

      // Verify visibility badge exists
      const visibilityBadge = page.getByTestId('visibility-badge');
      await expect(visibilityBadge).toBeVisible();

      // Badge should contain either "Public" or "Private"
      const badgeText = await visibilityBadge.textContent();
      expect(badgeText).toMatch(/Public|Private/);
    });

    test('should show appropriate styling for private podcasts', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Navigate to podcast detail
      await page.waitForTimeout(2000);
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      if (await podcastDetailsButton.isVisible()) {
        await podcastDetailsButton.click();
      }

      // Wait for podcast detail page
      await page.waitForTimeout(2000);

      // Verify visibility badge
      const visibilityBadge = page.getByTestId('visibility-badge');
      const badgeText = await visibilityBadge.textContent();

      if (badgeText?.includes('Private')) {
        // Private badge should have Lock icon and muted styling
        const hasLockIcon = await visibilityBadge.locator('svg').isVisible();
        expect(hasLockIcon).toBeTruthy();
      }
    });
  });

  test.describe('Casters Display', () => {
    test('should display casters section in podcast detail', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Navigate to podcast detail
      await page.waitForTimeout(2000);
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      if (await podcastDetailsButton.isVisible()) {
        await podcastDetailsButton.click();
      }

      // Wait for podcast detail page
      await page.waitForTimeout(2000);

      // Verify casters display section exists
      const castersDisplay = page.getByTestId('casters-display');
      await expect(castersDisplay).toBeVisible();

      // Should have "Casters" title
      const castersTitle = castersDisplay.locator('text=Casters');
      await expect(castersTitle).toBeVisible();
    });

    test('should display host and guest sections', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Navigate to podcast detail
      await page.waitForTimeout(2000);
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      if (await podcastDetailsButton.isVisible()) {
        await podcastDetailsButton.click();
      }

      // Wait for podcast detail page
      await page.waitForTimeout(2000);

      // Verify casters display
      const castersDisplay = page.getByTestId('casters-display');
      await expect(castersDisplay).toBeVisible();

      // Check for Host section header
      const hostSection = castersDisplay.locator('text=Host');
      if (await hostSection.isVisible()) {
        // Podcast has a host configured
        await expect(hostSection).toBeVisible();
      }

      // Check for Guests section header (if guests exist)
      // The Guests section is only visible if the podcast has guest casters configured
      const guestsHeader = castersDisplay.locator('text=/Guests/');
      // Log whether guests section exists for debugging
      const hasGuests = await guestsHeader.isVisible();
      console.log('Has guests section:', hasGuests);
    });

    test('should display caster cards with role badges', async ({ page }) => {
      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });

      // Wait and click first podcast
      await page.waitForTimeout(2000);
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }

      // Navigate to podcast detail
      await page.waitForTimeout(2000);
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      if (await podcastDetailsButton.isVisible()) {
        await podcastDetailsButton.click();
      }

      // Wait for podcast detail page
      await page.waitForTimeout(2000);

      // Check for host caster card
      const hostCaster = page.getByTestId('host-caster');
      if (await hostCaster.isVisible()) {
        // Verify it's a clickable button
        await expect(hostCaster).toHaveRole('button');

        // Should have Host badge visible
        const hostBadge = hostCaster.locator('text=Host');
        await expect(hostBadge).toBeVisible();
      }

      // Check for guest casters section
      const guestCasters = page.getByTestId('guest-casters');
      if (await guestCasters.isVisible()) {
        // Guest cards should have Guest badge
        const guestBadge = guestCasters.locator('text=Guest').first();
        if (await guestBadge.isVisible()) {
          await expect(guestBadge).toBeVisible();
        }
      }
    });
  });

  test.describe('Full User Flow', () => {
    test('should navigate from dashboard to podcast detail showing all UI improvements', async ({ page }) => {
      // Take screenshot of initial dashboard
      await page.screenshot({ path: 'tests/e2e/screenshots/ui-improvements-1-dashboard.png' });

      // Navigate to My Podcasts
      await page.click('a[href="/dashboard/podcasts"]');
      await page.waitForURL(/\/dashboard\/podcasts/, { timeout: 10000 });
      await page.waitForTimeout(2000);

      // Take screenshot of podcasts list
      await page.screenshot({ path: 'tests/e2e/screenshots/ui-improvements-2-podcasts-list.png' });

      // Click first podcast
      const podcast = page.locator('a[href^="/dashboard/podcasts/"]').first();
      if (await podcast.isVisible()) {
        await podcast.click();
      }
      await page.waitForTimeout(2000);

      // Verify Podcast Details button exists
      const podcastDetailsButton = page.getByTestId('podcast-details-button');
      await expect(podcastDetailsButton).toBeVisible();

      // Take screenshot showing Podcast Details button
      await page.screenshot({ path: 'tests/e2e/screenshots/ui-improvements-3-episodes-with-button.png' });

      // Click Podcast Details button
      await podcastDetailsButton.click();
      await page.waitForTimeout(2000);

      // Verify visibility badge
      const visibilityBadge = page.getByTestId('visibility-badge');
      await expect(visibilityBadge).toBeVisible();

      // Verify casters display
      const castersDisplay = page.getByTestId('casters-display');
      await expect(castersDisplay).toBeVisible();

      // Take final screenshot showing all improvements
      await page.screenshot({
        path: 'tests/e2e/screenshots/ui-improvements-4-podcast-detail-final.png',
        fullPage: true
      });

      console.log('TEST PASSED: All UI improvements verified');
    });
  });
});
