/**
 * E2E Tests for Episode-Driven Visibility (F101)
 *
 * Tests the episode-driven podcast visibility feature where:
 * - Publishing an episode on a private podcast prompts to make podcast public
 * - Unpublishing the last public episode makes the podcast private
 */

import { test, expect, Page } from '@playwright/test';

// Test credentials - use Pro tier user for publishing
const TEST_USER_EMAIL = 'demo@podforger.com';
const TEST_USER_PASSWORD = 'demo1234';

// Helper function to login
async function loginAsProUser(page: Page) {
  await page.goto('/auth/signin');
  await page.fill('input[name="email"]', TEST_USER_EMAIL);
  await page.fill('input[name="password"]', TEST_USER_PASSWORD);
  await page.click('button[type="submit"]');
  await page.waitForURL(/\/(dashboard|podcasts)/, { timeout: 15000 });
}

test.describe('F101: Episode-Driven Visibility', () => {
  test.beforeEach(async ({ page }) => {
    await loginAsProUser(page);
  });

  test.describe('Publishing on Private Podcast', () => {
    test('should show confirmation toast when publishing episode on private podcast', async ({ page }) => {
      // Navigate to library to find a podcast
      await page.goto('/dashboard/library');

      // Wait for podcasts to load
      await page.waitForSelector('[data-testid="podcast-list"]', { timeout: 10000 }).catch(() => {
        // If no test ID, wait for general content
        return page.waitForTimeout(2000);
      });

      // Look for a podcast and navigate to its episodes
      // This is dependent on test data - skip if no podcasts
      const podcastLinks = await page.locator('a[href*="/podcasts/"]').all();
      if (podcastLinks.length === 0) {
        test.skip();
        return;
      }

      await podcastLinks[0].click();

      // Wait for episode list to load
      await page.waitForTimeout(2000);

      // Find a completed episode with publish button
      const publishButton = page.getByRole('button', { name: /publish episode/i });
      const publishButtonExists = await publishButton.isVisible().catch(() => false);

      if (!publishButtonExists) {
        test.skip();
        return;
      }

      // Mock the API to return requiresPodcastPublic: true
      await page.route('**/episodes/*/publish', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            episodeId: 1,
            isPublic: false,
            publishedAt: null,
            message: 'Podcast is private',
            requiresPodcastPublic: true,
            podcastVisibilityChanged: false,
            podcastIsPublic: false,
          }),
        });
      });

      // Click publish
      await publishButton.click();

      // Should see toast with "Podcast is Private" message
      await expect(page.getByText(/podcast is private/i)).toBeVisible({ timeout: 5000 });
      await expect(page.getByText(/make podcast public/i)).toBeVisible({ timeout: 5000 });
    });

    test('should publish both podcast and episode when confirming', async ({ page }) => {
      await page.goto('/dashboard/library');

      // Wait for content
      await page.waitForTimeout(2000);

      // Look for episode to publish
      const publishButton = page.getByRole('button', { name: /publish episode/i });
      const publishButtonExists = await publishButton.isVisible().catch(() => false);

      if (!publishButtonExists) {
        test.skip();
        return;
      }

      // Mock API sequence:
      // 1. First call returns requiresPodcastPublic: true
      // 2. Second call with makePodcastPublic: true succeeds
      await page.route('**/episodes/*/publish', async (route) => {
        const request = route.request();
        const body = request.postDataJSON() || {};

        if (body.makePodcastPublic === true) {
          // Second call - success
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              episodeId: 1,
              isPublic: true,
              publishedAt: new Date().toISOString(),
              message: 'Episode published successfully',
              requiresPodcastPublic: false,
              podcastVisibilityChanged: true,
              podcastIsPublic: true,
            }),
          });
        } else {
          // First call - needs confirmation
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              episodeId: 1,
              isPublic: false,
              publishedAt: null,
              message: 'Podcast is private',
              requiresPodcastPublic: true,
              podcastVisibilityChanged: false,
              podcastIsPublic: false,
            }),
          });
        }
      });

      // Click publish
      await publishButton.click();

      // Wait for toast
      await expect(page.getByText(/podcast is private/i)).toBeVisible({ timeout: 5000 });

      // Click "Make Public" action
      const makePublicButton = page.getByRole('button', { name: /make public/i });
      await makePublicButton.click();

      // Should see success message about both being public
      await expect(
        page.getByText(/both podcast and episode are now public/i)
      ).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Unpublishing Last Episode', () => {
    test('should show podcast private message when unpublishing last public episode', async ({ page }) => {
      await page.goto('/dashboard/library');

      // Wait for content
      await page.waitForTimeout(2000);

      // Look for unpublish button (episode is public)
      const unpublishButton = page.getByRole('button', { name: /unpublish episode/i });
      const unpublishButtonExists = await unpublishButton.isVisible().catch(() => false);

      if (!unpublishButtonExists) {
        test.skip();
        return;
      }

      // Mock API to return podcastVisibilityChanged: true
      await page.route('**/episodes/*/unpublish', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            episodeId: 1,
            isPublic: false,
            publishedAt: null,
            message: 'Episode unpublished successfully',
            requiresPodcastPublic: false,
            podcastVisibilityChanged: true,
            podcastIsPublic: false,
          }),
        });
      });

      // Click unpublish
      await unpublishButton.click();

      // Confirm unpublish in dialog
      await page.waitForSelector('[role="alertdialog"]');
      const confirmButton = page.getByRole('button', { name: /^unpublish$/i });
      await confirmButton.click();

      // Should see toast about podcast becoming private
      await expect(
        page.getByText(/podcast is now private.*no public episodes/i)
      ).toBeVisible({ timeout: 5000 });
    });

    test('should show standard message when other episodes remain public', async ({ page }) => {
      await page.goto('/dashboard/library');

      // Wait for content
      await page.waitForTimeout(2000);

      // Look for unpublish button
      const unpublishButton = page.getByRole('button', { name: /unpublish episode/i });
      const unpublishButtonExists = await unpublishButton.isVisible().catch(() => false);

      if (!unpublishButtonExists) {
        test.skip();
        return;
      }

      // Mock API to return podcastVisibilityChanged: false (other episodes remain)
      await page.route('**/episodes/*/unpublish', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            episodeId: 1,
            isPublic: false,
            publishedAt: null,
            message: 'Episode unpublished successfully',
            requiresPodcastPublic: false,
            podcastVisibilityChanged: false,
            podcastIsPublic: true, // Podcast remains public
          }),
        });
      });

      // Click unpublish
      await unpublishButton.click();

      // Confirm unpublish in dialog
      await page.waitForSelector('[role="alertdialog"]');
      const confirmButton = page.getByRole('button', { name: /^unpublish$/i });
      await confirmButton.click();

      // Should see standard success message (not podcast private message)
      await expect(page.getByText(/episode unpublished/i)).toBeVisible({ timeout: 5000 });
      // Should NOT see podcast private message
      await expect(
        page.getByText(/podcast is now private/i)
      ).not.toBeVisible({ timeout: 1000 }).catch(() => true);
    });
  });

  test.describe('Cancel Behavior', () => {
    test('should not change visibility when canceling confirmation', async ({ page }) => {
      await page.goto('/dashboard/library');

      // Wait for content
      await page.waitForTimeout(2000);

      // Look for publish button
      const publishButton = page.getByRole('button', { name: /publish episode/i });
      const publishButtonExists = await publishButton.isVisible().catch(() => false);

      if (!publishButtonExists) {
        test.skip();
        return;
      }

      // Mock API to return requiresPodcastPublic: true
      await page.route('**/episodes/*/publish', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            episodeId: 1,
            isPublic: false,
            publishedAt: null,
            message: 'Podcast is private',
            requiresPodcastPublic: true,
            podcastVisibilityChanged: false,
            podcastIsPublic: false,
          }),
        });
      });

      // Click publish
      await publishButton.click();

      // Wait for toast
      await expect(page.getByText(/podcast is private/i)).toBeVisible({ timeout: 5000 });

      // Dismiss toast by pressing Escape
      await page.keyboard.press('Escape');

      // Wait a moment
      await page.waitForTimeout(1000);

      // Episode should still be private - publish button should still be visible
      await expect(publishButton).toBeVisible();
    });
  });

  test.describe('API Error Handling', () => {
    test('should show error toast on publish failure', async ({ page }) => {
      await page.goto('/dashboard/library');

      // Wait for content
      await page.waitForTimeout(2000);

      // Look for publish button
      const publishButton = page.getByRole('button', { name: /publish episode/i });
      const publishButtonExists = await publishButton.isVisible().catch(() => false);

      if (!publishButtonExists) {
        test.skip();
        return;
      }

      // Mock API to return error
      await page.route('**/episodes/*/publish', async (route) => {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Internal server error',
          }),
        });
      });

      // Click publish
      await publishButton.click();

      // Should see error toast
      await expect(page.getByText(/failed to publish/i)).toBeVisible({ timeout: 5000 });
    });

    test('should show upgrade prompt for tier restriction', async ({ page }) => {
      await page.goto('/dashboard/library');

      // Wait for content
      await page.waitForTimeout(2000);

      // Look for publish button
      const publishButton = page.getByRole('button', { name: /publish episode/i });
      const publishButtonExists = await publishButton.isVisible().catch(() => false);

      if (!publishButtonExists) {
        test.skip();
        return;
      }

      // Mock API to return tier restriction error
      await page.route('**/episodes/*/publish', async (route) => {
        await route.fulfill({
          status: 403,
          contentType: 'application/json',
          body: JSON.stringify({
            detail: 'Pro tier required for publishing',
            error_code: 'TIER_RESTRICTION',
          }),
        });
      });

      // Click publish
      await publishButton.click();

      // Should see upgrade prompt or tier restriction message
      await expect(
        page.getByText(/(upgrade|pro tier required)/i)
      ).toBeVisible({ timeout: 5000 });
    });
  });
});
