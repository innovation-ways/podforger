/**
 * E2E Tests for Schedules Page Podcast Logo Fix
 *
 * Tests that podcast logos are displayed correctly in the schedules page,
 * with proper fallback to default logo when custom logos are missing or fail to load.
 *
 * Issue: Podcasts without custom cover images were showing broken images
 * instead of the default fallback logo.
 *
 * Fix: Added PodcastCoverImage component with onError handler to gracefully
 * fallback to default logo when image fails to load.
 */

import { test, expect } from '../fixtures';

test.describe('Schedules Page - Podcast Logo Display', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user using fixture
    const email = `schedule-logo-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);
  });

  test.skip('should display podcast logos correctly in grid view', async ({ page }) => {
    // TODO: This test is not applicable to F099 calendar view
    // The schedules page uses a calendar layout (week/month/day views) not a grid of podcast cards.
    // Schedule events are displayed as calendar event cards showing podcast title and time, not as podcast cards.
    // This test should either be removed or rewritten to verify podcast logos in schedule event cards.

    // Navigate to schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('load');

    // Wait for schedules to load - check for stats bar
    await expect(page.getByText('Total')).toBeVisible({ timeout: 10000 });

    // Verify grid view is active
    await page.waitForTimeout(1000); // Wait for data to load

    // Check that podcast cards are visible
    const podcastCards = page.locator('[data-testid="card"]');
    const cardCount = await podcastCards.count();
    expect(cardCount).toBeGreaterThan(0);

    // Get all podcast images (both custom and fallback)
    const podcastImages = page.locator('img[alt*="Podcast"]');
    const fallbackIcons = page.locator('svg[data-testid="icon-mic"]');

    const imageCount = await podcastImages.count();
    const iconCount = await fallbackIcons.count();

    // Total podcast visuals should equal number of podcast cards
    // Each podcast should have either an image OR a fallback icon
    expect(imageCount + iconCount).toBeGreaterThanOrEqual(cardCount);

    // Verify that all displayed images have valid src attributes
    for (let i = 0; i < imageCount; i++) {
      const img = podcastImages.nth(i);
      const src = await img.getAttribute('src');
      expect(src).toBeTruthy();
      expect(src).toContain('/api/podcasts/');
    }
  });

  test.skip('should display default logo for podcasts without custom covers', async ({ page }) => {
    // TODO: This test is not applicable to F099 calendar view
    // The schedules page uses a calendar layout without podcast card grid.

    // Navigate to schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('load');

    // Wait for schedules to load - check for stats bar
    await expect(page.getByText('Total')).toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(1000);

    // Check for fallback icons (microphone icons in circular backgrounds)
    const fallbackIcons = page.locator('svg[data-testid="icon-mic"]');
    const iconCount = await fallbackIcons.count();

    // We know from the issue that podcasts 2 and 3 don't have custom covers
    // So we should see at least one fallback icon
    expect(iconCount).toBeGreaterThan(0);

    // Verify fallback icons are visible
    if (iconCount > 0) {
      await expect(fallbackIcons.first()).toBeVisible();
    }
  });

  test.skip('should not show broken images for any podcast', async ({ page }) => {
    // TODO: This test is not applicable to F099 calendar view
    // The schedules page uses a calendar layout without podcast card images.

    // Navigate to schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('load');

    // Wait for schedules to load - check for stats bar
    await expect(page.getByText('Total')).toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(2000); // Wait for all images to attempt loading

    // Get all images
    const allImages = page.locator('img[alt*="Podcast"]');
    const imageCount = await allImages.count();

    // Check each image for broken state
    for (let i = 0; i < imageCount; i++) {
      const img = allImages.nth(i);

      // Check if image is visible (not hidden due to error)
      const isVisible = await img.isVisible();

      if (isVisible) {
        // If visible, it should have loaded successfully
        // Check naturalWidth to ensure image loaded (not broken)
        const naturalWidth = await img.evaluate((el: HTMLImageElement) => el.naturalWidth);

        // A broken image typically has naturalWidth of 0
        // Our images should have actual dimensions
        expect(naturalWidth).toBeGreaterThan(0);
      }
    }
  });

  test.skip('should maintain logo display in list view', async ({ page }) => {
    // TODO: This test is not applicable to F099 calendar view
    // F099 uses week/month/day views (not grid/list toggle). Mobile has calendar/agenda toggle.

    // Navigate to schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('load');

    // Wait for schedules to load - check for stats bar
    await expect(page.getByText('Total')).toBeVisible({ timeout: 10000 });

    // Switch to list view (find the list view toggle button)
    const listViewButton = page.locator('button').filter({
      has: page.locator('svg[class*="List"]')
    }).or(page.locator('button[aria-label*="list"]'));

    if (await listViewButton.isVisible()) {
      await listViewButton.click();
      await page.waitForTimeout(500);

      // In list view, check that podcast logos are still displayed correctly
      const podcastImages = page.locator('img[alt*="Podcast"]');
      const fallbackIcons = page.locator('svg[data-testid="icon-mic"]');

      const imageCount = await podcastImages.count();
      const iconCount = await fallbackIcons.count();

      // Should have at least some visual representation for podcasts
      expect(imageCount + iconCount).toBeGreaterThan(0);
    }
  });

  test.skip('should handle multiple schedules per podcast correctly', async ({ page }) => {
    // TODO: This test is not applicable to F099 calendar view
    // Calendar view shows schedule events (time slots), not podcast cards.

    // Navigate to schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('load');

    // Wait for schedules to load - check for stats bar
    await expect(page.getByText('Total')).toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(1000);

    // Find the first podcast card (which should have multiple schedules based on the issue)
    const firstPodcastTitle = page.locator('[data-testid="card-title"]').first();
    await expect(firstPodcastTitle).toBeVisible();

    // The logo should be displayed once per podcast, not once per schedule
    // Verify that the podcast card has exactly one logo (image or fallback)
    const firstCard = page.locator('[data-testid="card"]').first();
    const imagesInCard = firstCard.locator('img[alt*="Podcast"]');
    const iconsInCard = firstCard.locator('svg[data-testid="icon-mic"]');

    const imageCount = await imagesInCard.count();
    const iconCount = await iconsInCard.count();

    // Should have exactly one visual representation (either image or icon)
    expect(imageCount + iconCount).toBe(1);
  });

  test.skip('should display consistent logo styling', async ({ page }) => {
    // TODO: This test is not applicable to F099 calendar view
    // Calendar view doesn't display podcast logos in the same way as card grid.

    // Navigate to schedules page
    await page.goto('/dashboard/schedules');
    await page.waitForLoadState('load');

    // Wait for schedules to load - check for stats bar
    await expect(page.getByText('Total')).toBeVisible({ timeout: 10000 });
    await page.waitForTimeout(1000);

    // Check that custom images have rounded corners (CSS class)
    const customImages = page.locator('img[alt*="Podcast"]');
    const customImageCount = await customImages.count();

    if (customImageCount > 0) {
      const firstImage = customImages.first();
      const className = await firstImage.getAttribute('class');
      expect(className).toContain('rounded-lg');
      expect(className).toContain('object-cover');
    }

    // Check that fallback icons are inside properly styled containers
    const fallbackContainers = page.locator('div').filter({
      has: page.locator('svg[data-testid="icon-mic"]')
    });

    const containerCount = await fallbackContainers.count();
    if (containerCount > 0) {
      const firstContainer = fallbackContainers.first();
      const className = await firstContainer.getAttribute('class');

      // Should have gradient background and rounded corners
      expect(className).toMatch(/bg-gradient|rounded-lg/);
    }
  });
});
