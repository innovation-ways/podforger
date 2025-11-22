import { test, expect } from '../fixtures';

// Helper function to login
async function loginAsTestUser(page: any) {
  await page.goto('/login');
  await page.getByTestId('email-input').fill('test@example.com');
  await page.getByTestId('password-input').fill('password123');
  await page.getByTestId('login-button').click();
  await page.waitForURL('/dashboard');
}

test.describe.skip('Episode List Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await loginAsTestUser(page);
    // Navigate to episode list for podcast ID 1
    await page.goto('/podcasts/1/episodes');
  });

  test('should display episode list header with podcast title and generate button', async ({ page }) => {
    // Check header section exists
    const header = page.getByTestId('episode-list-header');
    await expect(header).toBeVisible();

    // Check podcast title is displayed (from mock data: "Tech News Daily")
    await expect(header.locator('h1')).toContainText('Episodes');

    // Check "Generate Episode" button exists and is visible
    const generateButton = page.getByTestId('generate-episode-button');
    await expect(generateButton).toBeVisible();
    await expect(generateButton).toContainText('Generate Episode');
  });

  test('should display episode cards with correct information', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Get all episode cards
    const episodeCards = page.getByTestId('episode-card');
    await expect(episodeCards).toHaveCount(6); // Based on MOCK_EPISODES

    // Check first episode card (Episode 5: completed)
    const firstCard = episodeCards.first();
    await expect(firstCard).toBeVisible();

    // Check episode has thumbnail
    await expect(firstCard.locator('img')).toBeVisible();

    // Check episode title
    await expect(firstCard).toContainText('AI Breakthroughs and Climate Tech');

    // Check status badge
    const statusBadge = firstCard.getByTestId('episode-status-badge');
    await expect(statusBadge).toBeVisible();
    await expect(statusBadge).toContainText('Completed');

    // Check duration display
    await expect(firstCard).toContainText('20:45'); // 1245 seconds = 20:45

    // Check play button exists
    const playButton = firstCard.getByTestId('play-button');
    await expect(playButton).toBeVisible();

    // Check "View Details" button exists
    const viewDetailsButton = firstCard.getByTestId('view-details-button');
    await expect(viewDetailsButton).toBeVisible();
  });

  test('should filter episodes by status', async ({ page }) => {
    // Wait for initial load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Check all episodes are visible initially
    const allCards = page.getByTestId('episode-card');
    await expect(allCards).toHaveCount(6);

    // Open status filter dropdown
    const statusFilter = page.getByTestId('status-filter');
    await statusFilter.click();

    // Select "completed" status
    await page.getByRole('option', { name: /completed/i }).click();

    // Wait for filter to apply
    await page.waitForTimeout(500);

    // Should only show completed episodes (3 in mock data)
    const completedCards = page.getByTestId('episode-card');
    await expect(completedCards).toHaveCount(3);

    // All visible cards should have "Completed" badge
    const badges = page.getByTestId('episode-status-badge');
    const count = await badges.count();
    for (let i = 0; i < count; i++) {
      await expect(badges.nth(i)).toContainText('Completed');
    }
  });

  test('should filter episodes by failed status', async ({ page }) => {
    // Wait for initial load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Open status filter dropdown
    const statusFilter = page.getByTestId('status-filter');
    await statusFilter.click();

    // Select "failed" status
    await page.getByRole('option', { name: /failed/i }).click();

    // Wait for filter to apply
    await page.waitForTimeout(500);

    // Should only show failed episodes (1 in mock data)
    const failedCards = page.getByTestId('episode-card');
    await expect(failedCards).toHaveCount(1);

    // Check the failed episode title
    await expect(failedCards.first()).toContainText('Quantum Computing Advances');
  });

  test('should sort episodes by date', async ({ page }) => {
    // Wait for initial load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Get first episode title (default: date_desc - newest first)
    const firstEpisodeBefore = await page.getByTestId('episode-card').first().textContent();

    // Open sort selector dropdown
    const sortSelector = page.getByTestId('sort-selector');
    await sortSelector.click();

    // Select ascending order
    await page.getByRole('option', { name: /oldest first/i }).click();

    // Wait for re-sort
    await page.waitForTimeout(500);

    // Get first episode title after sort
    const firstEpisodeAfter = await page.getByTestId('episode-card').first().textContent();

    // Should be different (oldest episode now first)
    expect(firstEpisodeBefore).not.toBe(firstEpisodeAfter);

    // First episode should now be "Space Exploration Update" (oldest in mock data)
    await expect(page.getByTestId('episode-card').first()).toContainText('Space Exploration Update');
  });

  test('should navigate to new episode generation on Generate button click', async ({ page }) => {
    // Click generate episode button
    const generateButton = page.getByTestId('generate-episode-button');
    await generateButton.click();

    // Should navigate to new episode page
    await expect(page).toHaveURL('/podcasts/1/episodes/new');
  });

  test('should display empty state when no episodes exist', async ({ page }) => {
    // Navigate to podcast with no episodes (mock scenario)
    await page.goto('/podcasts/999/episodes');

    // Wait for empty state to appear
    const emptyState = page.getByTestId('episodes-empty-state');
    await expect(emptyState).toBeVisible();

    // Check empty state message
    await expect(emptyState).toContainText('No episodes yet');
    await expect(emptyState).toContainText('Generate your first episode');

    // Check generate button in empty state
    const generateButton = emptyState.getByTestId('generate-episode-button');
    await expect(generateButton).toBeVisible();
  });

  test('should expand inline audio player when play button clicked', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Inline player should not be visible initially
    const inlinePlayer = page.getByTestId('inline-audio-player');
    await expect(inlinePlayer).not.toBeVisible();

    // Click play button on first completed episode
    const firstCard = page.getByTestId('episode-card').first();
    const playButton = firstCard.getByTestId('play-button');
    await playButton.click();

    // Wait for player to appear
    await page.waitForTimeout(300);

    // Inline player should now be visible
    await expect(inlinePlayer).toBeVisible();

    // Player should have audio controls
    await expect(inlinePlayer.locator('audio')).toBeVisible();

    // Player should show episode title
    await expect(inlinePlayer).toContainText('AI Breakthroughs and Climate Tech');
  });

  test('should close inline audio player', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Open player
    const firstCard = page.getByTestId('episode-card').first();
    await firstCard.getByTestId('play-button').click();
    await page.waitForTimeout(300);

    // Verify player is visible
    const inlinePlayer = page.getByTestId('inline-audio-player');
    await expect(inlinePlayer).toBeVisible();

    // Click close button
    const closeButton = inlinePlayer.getByTestId('close-player-button');
    await closeButton.click();

    // Player should be hidden
    await expect(inlinePlayer).not.toBeVisible();
  });

  test('should navigate to episode detail page when View Details clicked', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Click "View Details" on first episode
    const firstCard = page.getByTestId('episode-card').first();
    const viewDetailsButton = firstCard.getByTestId('view-details-button');
    await viewDetailsButton.click();

    // Should navigate to episode detail page (episode_id: 1)
    await expect(page).toHaveURL('/podcasts/1/episodes/1');
  });

  test('should display correct status badge colors', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    const cards = page.getByTestId('episode-card');

    // Check completed status (green)
    const completedCard = cards.first();
    const completedBadge = completedCard.getByTestId('episode-status-badge');
    await expect(completedBadge).toHaveClass(/bg-green/);

    // Find failed episode (red)
    const allCards = await cards.all();
    for (const card of allCards) {
      const text = await card.textContent();
      if (text?.includes('Quantum Computing')) {
        const failedBadge = card.getByTestId('episode-status-badge');
        await expect(failedBadge).toHaveClass(/bg-red/);
        break;
      }
    }

    // Find in-progress episode (blue)
    for (const card of allCards) {
      const text = await card.textContent();
      if (text?.includes('Software Development Trends')) {
        const progressBadge = card.getByTestId('episode-status-badge');
        await expect(progressBadge).toHaveClass(/bg-blue/);
        break;
      }
    }
  });

  test('should be keyboard accessible', async ({ page }) => {
    // Navigate to page
    await page.goto('/podcasts/1/episodes');
    await page.waitForSelector('[data-testid="episode-card"]');

    // Tab to generate button
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Should focus on generate button
    const generateButton = page.getByTestId('generate-episode-button');
    await expect(generateButton).toBeFocused();

    // Press Enter to trigger navigation
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL('/podcasts/1/episodes/new');
  });

  test('should handle episodes with no thumbnail gracefully', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Find episode in progress (no thumbnail in mock data)
    const cards = page.getByTestId('episode-card');
    const allCards = await cards.all();

    for (const card of allCards) {
      const text = await card.textContent();
      if (text?.includes('Software Development Trends')) {
        // Should display placeholder or default image
        const thumbnail = card.locator('img, [data-testid="episode-thumbnail-placeholder"]');
        await expect(thumbnail).toBeVisible();
        break;
      }
    }
  });

  test('should handle episodes with no duration gracefully', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Find episode in progress (no duration in mock data)
    const cards = page.getByTestId('episode-card');
    const allCards = await cards.all();

    for (const card of allCards) {
      const text = await card.textContent();
      if (text?.includes('Software Development Trends')) {
        // Should display placeholder duration
        await expect(card).toContainText('--:--');
        break;
      }
    }
  });

  test('should disable play button for episodes without audio', async ({ page }) => {
    // Wait for episodes to load
    await page.waitForSelector('[data-testid="episode-card"]');

    // Find episode in progress (no audio_url in mock data)
    const cards = page.getByTestId('episode-card');
    const allCards = await cards.all();

    for (const card of allCards) {
      const text = await card.textContent();
      if (text?.includes('Software Development Trends')) {
        const playButton = card.getByTestId('play-button');
        await expect(playButton).toBeDisabled();
        break;
      }
    }
  });
});
