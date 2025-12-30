/**
 * Sample Podcasts Section E2E Tests (F091)
 *
 * Tests the landing page sample podcasts section functionality:
 * - Audio playback
 * - Info modal with podcast details
 * - Carousel navigation
 * - Layout consistency (fixed card heights)
 */

import { test, expect } from '@playwright/test';

test.describe('Sample Podcasts Section', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the landing page
    await page.goto('/');
    // Wait for the sample podcasts section to load
    await page.waitForSelector('[data-testid="sample-podcasts-section"]', { timeout: 10000 });
  });

  test('displays the Listen Now section with podcast cards', async ({ page }) => {
    // Check the section heading
    const heading = page.getByRole('heading', { name: 'Listen Now' });
    await expect(heading).toBeVisible();

    // Check that podcast carousel exists
    const carousel = page.getByTestId('podcast-carousel');
    await expect(carousel).toBeVisible();

    // Check that at least one podcast card is visible
    const cards = page.getByTestId('podcast-card');
    const cardCount = await cards.count();
    expect(cardCount).toBeGreaterThan(0);
  });

  test('podcast cards have uniform height', async ({ page }) => {
    // Scroll to the Listen Now section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Get all podcast cards
    const cards = page.getByTestId('podcast-card');
    const cardCount = await cards.count();

    if (cardCount > 1) {
      // Check that all cards have the same fixed height class
      for (let i = 0; i < cardCount; i++) {
        const card = cards.nth(i);
        await expect(card).toHaveClass(/h-\[340px\]/);
      }
    }
  });

  test('shows play button on card hover', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Get the first podcast card
    const firstCard = page.getByTestId('podcast-card').first();

    // Hover over the card
    await firstCard.hover();

    // Check if play button is visible (opacity change on hover)
    const playButton = firstCard.getByTestId('play-button');
    await expect(playButton).toBeVisible();
  });

  test('clicking show more opens info modal', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Click the first "..." button
    const showMoreButton = page.getByTestId('show-more-button').first();
    await showMoreButton.click();

    // Check that the modal opens
    const modal = page.getByTestId('podcast-info-modal');
    await expect(modal).toBeVisible();

    // Check that modal contains expected sections
    await expect(page.getByText('About')).toBeVisible();
    await expect(page.getByText('Hosts')).toBeVisible();
  });

  test('info modal displays podcast details', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Open the info modal
    const showMoreButton = page.getByTestId('show-more-button').first();
    await showMoreButton.click();

    // Check modal content
    const modal = page.getByTestId('podcast-info-modal');
    await expect(modal).toBeVisible();

    // Verify sections are present
    await expect(page.getByText('About')).toBeVisible();
    await expect(page.getByText('Hosts')).toBeVisible();
    await expect(page.getByText('AI-generated hosts create engaging dialogue')).toBeVisible();
  });

  test('info modal can be closed', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Open the modal
    const showMoreButton = page.getByTestId('show-more-button').first();
    await showMoreButton.click();

    // Wait for modal to be visible
    const modal = page.getByTestId('podcast-info-modal');
    await expect(modal).toBeVisible();

    // Click the close button
    const closeButton = page.getByRole('button', { name: /close/i });
    await closeButton.click();

    // Verify modal is closed
    await expect(modal).not.toBeVisible();
  });

  test('play button triggers audio playback', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Get the first card with audio (Innovation Ways Podcast has audio)
    const cards = page.getByTestId('podcast-card');
    const firstCard = cards.first();

    // Hover to show play button
    await firstCard.hover();

    // Click the play button
    const playButton = firstCard.getByTestId('play-button');
    await playButton.click();

    // Wait for toast notification (success or info message)
    // The toast should appear after clicking play
    await page.waitForTimeout(500);

    // Check for either "Playing" success toast or "No audio available" info toast
    const toastMessage = page.locator('[data-sonner-toast]').first();
    await expect(toastMessage).toBeVisible({ timeout: 5000 });
  });

  test('carousel navigation works', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Check for navigation buttons
    const nextButton = page.getByTestId('carousel-next');
    const prevButton = page.getByTestId('carousel-prev');

    // If there's a next button, click it
    if (await nextButton.isVisible()) {
      await nextButton.click();
      // Wait for carousel animation
      await page.waitForTimeout(500);

      // Now prev button should be visible
      await expect(prevButton).toBeVisible();
    }
  });

  test('podcast cards show latest episode info', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Check for "Latest Episode" text on cards
    const latestEpisodeLabels = page.getByText('Latest Episode');
    const count = await latestEpisodeLabels.count();
    expect(count).toBeGreaterThan(0);
  });

  test('Create Your Own Podcast link navigates to register', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Find and click the "Create Your Own Podcast" link
    const createLink = page.getByRole('link', { name: 'Create Your Own Podcast' });
    await expect(createLink).toBeVisible();

    // Check href
    await expect(createLink).toHaveAttribute('href', '/register');
  });

  test('modal play button triggers audio', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Open the modal for a podcast with audio
    const showMoreButtons = page.getByTestId('show-more-button');
    await showMoreButtons.first().click();

    // Wait for modal
    const modal = page.getByTestId('podcast-info-modal');
    await expect(modal).toBeVisible();

    // Check if modal play button exists (only for podcasts with audio)
    const modalPlayButton = page.getByTestId('modal-play-button');
    if (await modalPlayButton.isVisible()) {
      await modalPlayButton.click();

      // Wait for toast
      await page.waitForTimeout(500);
      const toastMessage = page.locator('[data-sonner-toast]').first();
      await expect(toastMessage).toBeVisible({ timeout: 5000 });
    }
  });

  test('accessibility - play buttons have proper aria-labels', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Get a play button and check aria-label
    const firstCard = page.getByTestId('podcast-card').first();
    await firstCard.hover();

    const playButton = firstCard.getByTestId('play-button');
    const ariaLabel = await playButton.getAttribute('aria-label');

    // Should contain "Play" or "Pause"
    expect(ariaLabel).toMatch(/Play|Pause/);
  });

  test('accessibility - show more buttons have proper aria-labels', async ({ page }) => {
    // Scroll to the section
    await page.getByRole('heading', { name: 'Listen Now' }).scrollIntoViewIfNeeded();

    // Get a show more button and check aria-label
    const showMoreButton = page.getByTestId('show-more-button').first();
    const ariaLabel = await showMoreButton.getAttribute('aria-label');

    expect(ariaLabel).toContain('Show more about');
  });
});
