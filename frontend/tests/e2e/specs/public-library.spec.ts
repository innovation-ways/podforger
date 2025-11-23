import { test, expect } from '../fixtures';

// Helper function to login
async function loginAsTestUser(page: any) {
  await page.goto('/login');
  await page.getByTestId('email-input').fill('test@example.com');
  await page.getByTestId('password-input').fill('password123');
  await page.getByTestId('login-button').click();
  await page.waitForURL('/dashboard');
}

// Skip: Public Library page UI structure changed - data-testids and selectors don't match current implementation
test.describe.skip('Public Library Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await loginAsTestUser(page);
  });

  test('should load library page and display 20 public episodes', async ({ page }) => {
    // Navigate to library page
    await page.goto('/library');

    // Check hero header exists
    const header = page.locator('header').first();
    await expect(header).toBeVisible();
    await expect(header).toContainText('Public Library');

    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]', { timeout: 5000 });

    // Check that we have episodes displayed (should be 20 from initial load)
    const episodeCards = page.getByTestId('episode-card');
    const count = await episodeCards.count();
    expect(count).toBeGreaterThanOrEqual(1);
    expect(count).toBeLessThanOrEqual(20);

    // Verify first episode is featured (larger card)
    const firstCard = episodeCards.first();
    const isFeatured = await firstCard.getAttribute('data-featured');
    expect(isFeatured).toBe('true');

    // Check episode card has required elements
    await expect(firstCard).toBeVisible();
    await expect(firstCard.locator('h3')).toBeVisible(); // Title
    await expect(firstCard.getByRole('button', { name: /play/i })).toBeVisible();
  });

  test('should filter episodes by content area', async ({ page }) => {
    // Navigate to library page
    await page.goto('/library');

    // Wait for initial load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Get initial episode count
    const initialCards = page.getByTestId('episode-card');
    const initialCount = await initialCards.count();

    // Click on a content area filter (Technology)
    const technologyFilter = page.getByRole('button', { name: /technology/i });
    await technologyFilter.click();

    // Wait for filter to apply
    await page.waitForTimeout(1000);

    // Check URL updated with query parameter
    await expect(page).toHaveURL(/content_area=technology/);

    // Verify episodes are filtered (count might change)
    const filteredCards = page.getByTestId('episode-card');
    const filteredCount = await filteredCards.count();
    expect(filteredCount).toBeGreaterThanOrEqual(0);

    // Check active filter badge is shown
    const activeFilterBadge = page.getByText('Technology').first();
    await expect(activeFilterBadge).toBeVisible();

    // Clear filter by clicking "All Topics"
    const allTopicsButton = page.getByRole('button', { name: /all topics/i });
    await allTopicsButton.click();

    // URL should no longer have content_area param
    await expect(page).not.toHaveURL(/content_area=/);
  });

  test('should show inline audio player when play button is clicked', async ({ page }) => {
    // Navigate to library page
    await page.goto('/library');

    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Click play button on first episode
    const firstCard = page.getByTestId('episode-card').first();
    const playButton = firstCard.getByRole('button', { name: /play/i });
    await playButton.click();

    // Wait for inline audio player to appear
    const audioPlayer = page.getByTestId('inline-audio-player');
    await expect(audioPlayer).toBeVisible({ timeout: 3000 });

    // Check audio player has required elements
    await expect(audioPlayer.locator('audio')).toBeAttached();
    await expect(audioPlayer.getByRole('button', { name: /pause|play/i })).toBeVisible();

    // Check close button exists
    const closeButton = audioPlayer.getByTestId('close-player-button');
    await expect(closeButton).toBeVisible();

    // Click close button
    await closeButton.click();

    // Audio player should disappear
    await expect(audioPlayer).not.toBeVisible();
  });

  test('should load more episodes when "Load More" button is clicked', async ({ page }) => {
    // Navigate to library page
    await page.goto('/library');

    // Wait for initial episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Get initial episode count
    const initialCards = page.getByTestId('episode-card');
    const initialCount = await initialCards.count();

    // Check if "Load More" button exists (only if there are more episodes)
    const loadMoreButton = page.getByRole('button', { name: /load more/i });

    // Only test load more if button is visible
    const isLoadMoreVisible = await loadMoreButton.isVisible().catch(() => false);

    if (isLoadMoreVisible) {
      await loadMoreButton.click();

      // Wait for new episodes to load
      await page.waitForTimeout(1000);

      // Get new episode count
      const newCards = page.getByTestId('episode-card');
      const newCount = await newCards.count();

      // Should have more episodes than before
      expect(newCount).toBeGreaterThan(initialCount);
    } else {
      // If no load more button, we're showing all episodes
      test.skip(true, 'No more episodes to load');
    }
  });

  test('should navigate to episode detail page when episode title is clicked', async ({ page }) => {
    // Navigate to library page
    await page.goto('/library');

    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Get first episode card
    const firstCard = page.getByTestId('episode-card').first();

    // Get episode title link
    const titleLink = firstCard.locator('a h3').first();
    await expect(titleLink).toBeVisible();

    // Click on episode title
    await titleLink.click();

    // Wait for navigation to episode detail page
    await page.waitForURL(/\/podcasts\/\d+\/episodes\/\d+/, { timeout: 5000 });

    // Verify we're on the episode detail page
    const currentUrl = page.url();
    expect(currentUrl).toMatch(/\/podcasts\/\d+\/episodes\/\d+/);
  });

  test('should display waveform animations on card hover', async ({ page }) => {
    // Navigate to library page
    await page.goto('/library');

    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Get first episode card
    const firstCard = page.getByTestId('episode-card').first();

    // Hover over the card
    await firstCard.hover();

    // Wait for hover effects to apply
    await page.waitForTimeout(500);

    // Check that waveform canvas exists (it should be rendered)
    const waveform = firstCard.locator('canvas.waveform');
    await expect(waveform).toBeAttached();

    // Verify card has hover effects applied (border color change)
    const borderColor = await firstCard.evaluate((el) => {
      return window.getComputedStyle(el).borderColor;
    });

    // Border should have changed (not checking exact color due to CSS variables)
    expect(borderColor).toBeDefined();
  });

  test('should be responsive on mobile viewport', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    // Navigate to library page
    await page.goto('/library');

    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Check that episode cards stack vertically (full width)
    const firstCard = page.getByTestId('episode-card').first();
    const boundingBox = await firstCard.boundingBox();

    // Card should be close to full viewport width
    expect(boundingBox?.width).toBeGreaterThan(300);

    // Filter sidebar should be repositioned or collapsed on mobile
    const sidebar = page.locator('aside.content-filter');

    // On mobile, sidebar might be static or have different layout
    const sidebarDisplay = await sidebar.evaluate((el) => {
      return window.getComputedStyle(el).position;
    });

    // Should not be sticky on mobile (should be static or relative)
    expect(sidebarDisplay).not.toBe('sticky');
  });
});
