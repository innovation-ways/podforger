/**
 * Podcast Episodes Display E2E Test
 *
 * Verifies that all completed episodes are displayed in the podcast detail view.
 * This test was created to prevent regression of the issue where only some
 * completed episodes were shown due to pagination with mixed status episodes.
 *
 * Bug Fix: The frontend was fetching all episodes (including failed ones) and
 * filtering client-side, but pagination limited results to 20 per page. When
 * many failed episodes existed, only a few completed episodes appeared in the
 * first page. The fix was to pass status='completed' to the API to fetch
 * only completed episodes.
 */

import { test, expect } from '@playwright/test';

test.describe('Podcast Episodes Display', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('http://localhost:3000/auth/signin');
    await page.waitForLoadState('networkidle');
    await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
    await page.fill('#password', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);
  });

  test('should display all completed episodes for a podcast', async ({ page }) => {
    // Navigate to a podcast with multiple completed episodes
    await page.goto('http://localhost:3000/dashboard/podcasts/9');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Wait for episodes to load
    await page.waitForSelector('text=/Episodes \\(\\d+\\)/');

    // Get the episode count from the header
    const episodeCountText = await page.textContent('text=/Episodes \\(\\d+\\)/');
    const match = episodeCountText?.match(/Episodes \((\d+)\)/);
    const displayedCount = match ? parseInt(match[1], 10) : 0;

    // The podcast should have 9 completed episodes
    expect(displayedCount).toBe(9);

    // Verify some specific episode numbers are visible (older ones that were missing before)
    // Episode 28, 16, 15, 3, 2, 1 were not showing before due to pagination issue
    const pageText = await page.innerText('body');

    // Check for older episodes that were missing before the fix
    expect(pageText).toContain('Episode 28');
    expect(pageText).toContain('Episode 1');
  });

  test('should request only completed episodes from API', async ({ page }) => {
    // Intercept API requests to verify the status filter is passed
    const apiRequests: string[] = [];

    page.on('request', request => {
      const url = request.url();
      if (url.includes('/episodes/podcasts/')) {
        apiRequests.push(url);
      }
    });

    // Navigate to podcast detail page
    await page.goto('http://localhost:3000/dashboard/podcasts/9');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Verify the API request includes status=completed filter
    const episodeRequest = apiRequests.find(url => url.includes('/episodes/podcasts/9/episodes'));
    expect(episodeRequest).toBeDefined();
    expect(episodeRequest).toContain('status=completed');
  });

  test('should show correct episode count in the episodes section', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/podcasts/9');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Wait for episodes section to load and verify count
    await page.waitForSelector('text=/Episodes \\(\\d+\\)/');
    const sectionText = await page.textContent('text=/Episodes \\(\\d+\\)/');
    const sectionMatch = sectionText?.match(/Episodes \((\d+)\)/);
    const sectionCount = sectionMatch ? parseInt(sectionMatch[1], 10) : 0;

    // Should show all 9 completed episodes
    expect(sectionCount).toBe(9);

    // Verify individual episode entries exist by counting Episode cards
    const episodeCards = page.locator('text=/^Episode \\d+$/');
    const cardCount = await episodeCards.count();
    expect(cardCount).toBeGreaterThanOrEqual(9);
  });

  test('should display full episode titles without truncation', async ({ page }) => {
    // Navigate to the episodes list page for the podcast
    await page.goto('http://localhost:3000/podcasts/9/episodes');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Wait for episode titles to load
    await page.waitForSelector('h3');

    // Get all episode title headings
    const titleElements = page.locator('h3');
    const titleCount = await titleElements.count();

    // Ensure there are episodes displayed
    expect(titleCount).toBeGreaterThan(0);

    // Check that none of the title elements have line-clamp CSS classes
    for (let i = 0; i < titleCount; i++) {
      const titleElement = titleElements.nth(i);
      const className = await titleElement.getAttribute('class');

      // Verify no truncation classes are applied to episode titles
      if (className) {
        expect(className).not.toContain('line-clamp-1');
        expect(className).not.toContain('line-clamp-2');
        expect(className).not.toContain('truncate');
      }
    }

    // Verify that long titles can wrap to multiple lines by checking break-words class
    const firstTitle = titleElements.first();
    const firstClassName = await firstTitle.getAttribute('class');
    expect(firstClassName).toContain('break-words');
  });

  test('should display full episode titles on dashboard episodes page', async ({ page }) => {
    // Navigate to the dashboard episodes page
    await page.goto('http://localhost:3000/dashboard/episodes');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Wait for episode titles to load
    await page.waitForSelector('h3');

    // Get all episode title headings
    const titleElements = page.locator('h3');
    const titleCount = await titleElements.count();

    // Ensure there are episodes displayed
    expect(titleCount).toBeGreaterThan(0);

    // Check that none of the title elements have line-clamp CSS classes
    for (let i = 0; i < Math.min(titleCount, 5); i++) {
      const titleElement = titleElements.nth(i);
      const className = await titleElement.getAttribute('class');

      // Verify no truncation classes are applied to episode titles
      if (className) {
        expect(className).not.toContain('line-clamp-1');
        expect(className).not.toContain('line-clamp-2');
        expect(className).not.toContain('truncate');
      }
    }
  });

  test('should have cursor pointer on episode items to indicate clickability', async ({ page }) => {
    // Navigate to a podcast with completed episodes
    await page.goto('http://localhost:3000/dashboard/podcasts/9');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Wait for episodes to load
    await page.waitForSelector('text=/Episodes \\(\\d+\\)/');

    // Get all episode buttons/items
    const episodeItems = page.locator('[data-testid^="episode-item-"]');
    const itemCount = await episodeItems.count();

    // Ensure there are episodes displayed
    expect(itemCount).toBeGreaterThan(0);

    // Check that each episode item has the cursor-pointer class
    for (let i = 0; i < Math.min(itemCount, 5); i++) {
      const episodeItem = episodeItems.nth(i);
      const className = await episodeItem.getAttribute('class');

      // Verify cursor-pointer class is present
      expect(className).toContain('cursor-pointer');
    }

    // Additionally verify that hovering over an episode item shows pointer cursor
    const firstEpisode = episodeItems.first();
    await firstEpisode.hover();

    // Check computed cursor style (this is a best-effort check)
    const cursorStyle = await firstEpisode.evaluate((el) => {
      return window.getComputedStyle(el).cursor;
    });

    // The cursor should be 'pointer'
    expect(cursorStyle).toBe('pointer');
  });
});
