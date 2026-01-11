/**
 * F107: Episode Generation Progress E2E Tests
 *
 * Tests for the floating progress card that shows real-time
 * feedback during manual episode generation.
 */

import { test, expect } from '../fixtures';
import type { Page } from '@playwright/test';

// Helper to wait for and verify floating card appears
async function waitForFloatingCard(page: Page) {
  await expect(page.getByTestId('episode-generation-floating-card')).toBeVisible({
    timeout: 10000,
  });
}

// Helper to mock episode generation response
async function mockGenerateEpisode(page: Page, response: object) {
  await page.route('**/api/v1/episodes/generate', async (route) => {
    await route.fulfill({
      status: 202,
      contentType: 'application/json',
      body: JSON.stringify(response),
    });
  });
}

// Helper to mock episode status polling
async function mockEpisodeStatus(page: Page, episodeId: number, statusSequence: object[]) {
  let callIndex = 0;
  await page.route(`**/api/v1/episodes/${episodeId}/status`, async (route) => {
    const response = statusSequence[Math.min(callIndex, statusSequence.length - 1)];
    callIndex++;
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(response),
    });
  });
}

test.describe('Episode Generation Progress - F107', () => {
  test.describe('Floating Card Appearance', () => {
    test('should show floating card after triggering manual generation', async ({
      page,
      authPage,
      podcastsPage,
    }) => {
      // Login
      await authPage.loginAsTestUser();

      // Mock the generate episode response
      await mockGenerateEpisode(page, {
        episodeId: 123,
        podcastId: 456,
        episodeNumber: 5,
        status: 'pending',
      });

      // Mock the status polling endpoint
      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'pending', progressPercent: 0 },
        { episodeId: 123, status: 'generating_content', progressPercent: 15 },
      ]);

      // Navigate to podcast and start generation
      await page.goto('/dashboard/podcasts/456/episodes/new');

      // Wait for the page to load
      await expect(page.getByTestId('generate-episode-button')).toBeVisible();

      // Click generate
      await page.getByTestId('generate-episode-button').click();

      // Verify floating card appears
      await waitForFloatingCard(page);

      // Verify card shows podcast info
      await expect(page.getByTestId('episode-generation-floating-card')).toContainText(
        /Episode #5/
      );
    });

    test('should persist floating card across page navigation', async ({
      page,
      authPage,
    }) => {
      await authPage.loginAsTestUser();

      // Set up sessionStorage with active generation data
      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      // Mock status endpoint
      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'writing_script', progressPercent: 50 },
      ]);

      // Navigate to dashboard
      await page.goto('/dashboard');

      // Verify card is visible
      await waitForFloatingCard(page);

      // Navigate to a different page
      await page.goto('/dashboard/library');

      // Card should still be visible
      await waitForFloatingCard(page);
    });
  });

  test.describe('Progress Updates', () => {
    test('should show progress percentage and status label', async ({ page, authPage }) => {
      await authPage.loginAsTestUser();

      // Set up active generation
      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      // Mock status to show 50% progress
      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'writing_script', progressPercent: 50 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Verify progress percentage is shown
      await expect(page.getByTestId('episode-generation-floating-card')).toContainText('50%');

      // Verify spinner is visible during generation
      await expect(page.getByTestId('generation-spinner')).toBeVisible();
    });
  });

  test.describe('Completion States', () => {
    test('should show success state when episode is completed', async ({ page, authPage }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'completed', progressPercent: 100 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Verify success state
      await expect(page.getByTestId('completed-icon')).toBeVisible();
      await expect(page.getByTestId('episode-generation-floating-card')).toContainText(
        /Episode Ready/
      );

      // Verify "View Episode" button is present
      await expect(page.getByRole('button', { name: /View Episode/i })).toBeVisible();
    });

    test('should show failed state with retry button', async ({ page, authPage }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'failed', progressPercent: 30 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Verify failed state
      await expect(page.getByTestId('failed-icon')).toBeVisible();
      await expect(page.getByTestId('episode-generation-floating-card')).toContainText(
        /Generation Failed/
      );

      // Verify retry button is present
      await expect(page.getByRole('button', { name: /Retry/i })).toBeVisible();
    });
  });

  test.describe('User Interactions', () => {
    test('should dismiss card when X button clicked', async ({ page, authPage }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'writing_script', progressPercent: 50 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Click dismiss button
      await page.getByTestId('dismiss-button').click();

      // Card should be hidden
      await expect(page.getByTestId('episode-generation-floating-card')).not.toBeVisible();

      // SessionStorage should be cleared
      const storageValue = await page.evaluate(() =>
        sessionStorage.getItem('podforger_active_generation')
      );
      expect(storageValue).toBeNull();
    });

    test('should minimize/expand card when toggle button clicked', async ({
      page,
      authPage,
    }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'writing_script', progressPercent: 50 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Verify expanded state (card content visible)
      await expect(page.getByTestId('card-content')).toBeVisible();

      // Click minimize
      await page.getByTestId('minimize-button').click();

      // Content should be hidden (minimized)
      await expect(page.getByTestId('card-content')).not.toBeVisible();

      // Click again to expand
      await page.getByTestId('minimize-button').click();

      // Content should be visible again
      await expect(page.getByTestId('card-content')).toBeVisible();
    });

    test('should dismiss card on Escape key', async ({ page, authPage }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'writing_script', progressPercent: 50 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Press Escape
      await page.keyboard.press('Escape');

      // Card should be hidden
      await expect(page.getByTestId('episode-generation-floating-card')).not.toBeVisible();
    });

    test('should navigate to episode detail when "View Episode" clicked', async ({
      page,
      authPage,
    }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'completed', progressPercent: 100 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Click View Episode
      await page.getByRole('button', { name: /View Episode/i }).click();

      // Should navigate to episode detail page
      await expect(page).toHaveURL(/\/podcasts\/456\/episodes\/123/);
    });
  });

  test.describe('Accessibility', () => {
    test('should have proper ARIA attributes', async ({ page, authPage }) => {
      await authPage.loginAsTestUser();

      await page.evaluate(() => {
        sessionStorage.setItem(
          'podforger_active_generation',
          JSON.stringify({
            episodeId: 123,
            podcastId: 456,
            podcastName: 'Test Podcast',
            episodeNumber: 5,
            startedAt: Date.now(),
          })
        );
      });

      await mockEpisodeStatus(page, 123, [
        { episodeId: 123, status: 'writing_script', progressPercent: 50 },
      ]);

      await page.goto('/dashboard');
      await waitForFloatingCard(page);

      // Check role="status"
      await expect(page.getByRole('status')).toBeVisible();

      // Check aria-live
      const card = page.getByTestId('episode-generation-floating-card');
      await expect(card).toHaveAttribute('aria-live', 'polite');

      // Check accessible labels on buttons
      await expect(page.getByLabel(/Dismiss/i)).toBeVisible();
      await expect(page.getByLabel(/Minimize/i)).toBeVisible();
    });
  });
});
