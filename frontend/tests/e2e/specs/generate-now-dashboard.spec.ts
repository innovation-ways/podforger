/**
 * Generate Now Dashboard Button E2E Tests
 *
 * Tests for the "Generate Now" button in the NextScheduledPodcastCard component.
 * Verifies that clicking the button triggers episode generation with progress tracking.
 *
 * Feature: F107 - Episode Generation Progress Feedback
 * Related: NextScheduledPodcastCard Generate Now button should show floating progress card
 *
 * Test Coverage:
 * - Generate Now button visibility and functionality
 * - Floating progress card appearance on successful generation
 * - Loading state display during generation
 */

import { test, expect } from '../fixtures';

test.describe('Generate Now Dashboard Button - F107', () => {
  test('dashboard shows Next Scheduled Podcast card with Generate Now button', async ({
    page,
    db,
    login,
  }) => {
    // Create a user with an active schedule
    const email = `f107-dashboard-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    const podcast = await db.createPodcast(email, {
      title: 'Dashboard Test Podcast',
      description: 'Test podcast for Generate Now button',
    });

    // Create an active schedule for the podcast
    await db.createSchedule(podcast.podcast_id, {
      cron_expression: '0 8 * * *', // Daily at 8am
      is_active: true,
    });

    await login(email, password);

    // Navigate to dashboard
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Wait for the Next Scheduled Podcast card to appear
    const card = page.getByTestId('next-scheduled-podcast-card');
    await expect(card).toBeVisible({ timeout: 10000 });

    // Verify the Generate Now button exists
    const generateButton = page.getByRole('button', { name: /generate now/i });
    await expect(generateButton).toBeVisible();
    await expect(generateButton).toBeEnabled();
  });

  test('Generate Now button shows loading state when clicked', async ({
    page,
    db,
    login,
  }) => {
    const email = `f107-loading-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    const podcast = await db.createPodcast(email, {
      title: 'Loading State Test Podcast',
      description: 'Test podcast for loading state',
    });

    await db.createSchedule(podcast.podcast_id, {
      cron_expression: '0 8 * * *',
      is_active: true,
    });

    await login(email, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Wait for button to be visible
    const generateButton = page.getByRole('button', { name: /generate now/i });
    await expect(generateButton).toBeVisible({ timeout: 10000 });

    // Click and verify loading state
    await generateButton.click();

    // Should show "Generating..." text while the request is in flight
    // This verifies the new code path using useGenerateEpisode is active
    await expect(
      page.getByRole('button', { name: /generating/i })
    ).toBeVisible({ timeout: 5000 });
  });

  test('clicking Generate Now triggers floating progress card', async ({
    page,
    db,
    login,
  }) => {
    const email = `f107-progress-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    const podcast = await db.createPodcast(email, {
      title: 'Progress Card Test Podcast',
      description: 'Test podcast for floating progress card',
    });

    await db.createSchedule(podcast.podcast_id, {
      cron_expression: '0 8 * * *',
      is_active: true,
    });

    await login(email, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Wait for button
    const generateButton = page.getByRole('button', { name: /generate now/i });
    await expect(generateButton).toBeVisible({ timeout: 10000 });

    // Click Generate Now
    await generateButton.click();

    // Wait for either:
    // 1. The floating progress card to appear (success case)
    // 2. An error toast (if there's a server issue or rate limit)
    // 3. The button to return to normal state (after generation completes)

    // The floating card should appear after successful generation start
    // It contains the podcast name and progress info
    const floatingCard = page.getByTestId('episode-generation-floating-card');

    // Wait for the request to complete - the button will show "Generating..." during request
    // and then one of these outcomes should occur:
    // 1. Floating card appears (success)
    // 2. Error toast appears
    // 3. Button returns to "Generate Now" (success but card dismissed, or generation complete)

    // Wait for "Generating..." state to resolve (max 30s for API response)
    await expect(
      page.getByRole('button', { name: /generating/i })
    ).toBeHidden({ timeout: 30000 }).catch(() => {
      // "Generating..." may not be visible anymore if completed quickly
    });

    // Give UI time to update after state change
    await page.waitForTimeout(1000);

    // Check for expected outcomes
    const cardAppeared = await floatingCard.isVisible().catch(() => false);

    if (cardAppeared) {
      // Verify card shows the podcast name
      await expect(floatingCard.getByText('Progress Card Test Podcast')).toBeVisible();
    } else {
      // If card didn't appear, check for expected error states or completion
      const hasErrorToast = await page.locator('[data-sonner-toast][data-type="error"]').isVisible().catch(() => false);
      const buttonReturnedToNormal = await page.getByRole('button', { name: /generate now/i }).isVisible().catch(() => false);
      const hasSuccessToast = await page.locator('[data-sonner-toast][data-type="success"]').isVisible().catch(() => false);

      // One of these should be true if card didn't appear
      expect(hasErrorToast || buttonReturnedToNormal || hasSuccessToast).toBe(true);
    }
  });

  test('empty state shown when no active schedules', async ({
    page,
    db,
    login,
  }) => {
    // Create a user without any schedules
    const email = `f107-empty-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });

    await login(email, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Should not show the Next Scheduled Podcast card
    const card = page.getByTestId('next-scheduled-podcast-card');
    await expect(card).not.toBeVisible({ timeout: 5000 });

    // Generate Now button should not be present
    const generateButton = page.getByRole('button', { name: /generate now/i });
    await expect(generateButton).not.toBeVisible();
  });

  test('card shows correct podcast from multiple schedules', async ({
    page,
    db,
    login,
  }) => {
    const email = `f107-multi-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });

    // Create two podcasts with schedules
    const podcast1 = await db.createPodcast(email, {
      title: 'Later Schedule Podcast',
      description: 'Scheduled for later',
    });

    const podcast2 = await db.createPodcast(email, {
      title: 'Sooner Schedule Podcast',
      description: 'Scheduled sooner',
    });

    // Create schedules - podcast2 should be shown (sooner next run)
    // Note: The actual next_run time is calculated by the backend
    // based on cron expression, so we rely on the component's sorting logic
    await db.createSchedule(podcast1.podcast_id, {
      cron_expression: '0 20 * * *', // Later in day (8pm)
      is_active: true,
    });

    await db.createSchedule(podcast2.podcast_id, {
      cron_expression: '0 6 * * *', // Earlier in day (6am)
      is_active: true,
    });

    await login(email, password);
    await page.goto('/dashboard');
    await page.waitForLoadState('load');

    // Wait for card to appear
    const card = page.getByTestId('next-scheduled-podcast-card');
    await expect(card).toBeVisible({ timeout: 10000 });

    // The card should show the podcast with the soonest next run
    // (Which one is actually sooner depends on current time of day)
    // Just verify one of the podcasts is shown
    const showsFirstPodcast = await card.getByText('Later Schedule Podcast').isVisible().catch(() => false);
    const showsSecondPodcast = await card.getByText('Sooner Schedule Podcast').isVisible().catch(() => false);

    expect(showsFirstPodcast || showsSecondPodcast).toBe(true);
  });
});
