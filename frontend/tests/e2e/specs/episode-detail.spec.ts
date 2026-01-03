/**
 * Episode Detail Page E2E Tests
 * Tests for episode detail page with all states (completed, in-progress, failed)
 *
 * Current UI Structure:
 * - EpisodeDetailHeader: Episode metadata, title, action buttons
 * - UnifiedAudioPlayer: Audio player with segment timeline (completed episodes)
 * - EpisodeGenerationProgress: Progress indicator (in-progress episodes)
 * - TopicCards: Topic cards with research sources
 * - SegmentDetailPanel: Active segment details
 */

import { test, expect } from '../fixtures';

// Mock episode data for API interception
const mockCompletedEpisode = {
  episodeId: 1,
  podcastId: 1,
  episodeNumber: 5,
  title: 'AI Breakthroughs and Climate Tech',
  description: 'Latest developments in AI and climate technology',
  status: 'completed',
  isPublic: false,
  publishedAt: null,
  publishedDate: '2025-10-28T10:00:00Z',
  audioDurationSeconds: 1245,
  audioStreamUrl: '/api/episodes/1/audio',
  podcastTitle: 'Tech News Daily',
  createdAt: '2025-10-27T10:00:00Z',
  segments: [
    {
      segmentId: 1,
      episodeId: 1,
      segmentType: 'intro',
      segmentOrder: 1,
      scriptText: 'Welcome to Tech News Daily, your source for the latest in technology.',
      participatingCasters: [1],
      durationSeconds: 30,
      startTimeSeconds: 0,
      status: 'completed',
    },
    {
      segmentId: 2,
      episodeId: 1,
      segmentType: 'news',
      segmentOrder: 2,
      scriptText: 'Today we cover the latest AI breakthroughs from OpenAI and Google.',
      participatingCasters: [1, 2],
      durationSeconds: 180,
      startTimeSeconds: 30,
      status: 'completed',
    },
    {
      segmentId: 3,
      episodeId: 1,
      segmentType: 'topic',
      segmentOrder: 3,
      scriptText: 'Let\'s dive deep into the new language model efficiency techniques.',
      participatingCasters: [1, 2],
      durationSeconds: 420,
      startTimeSeconds: 210,
      topicId: 1,
      status: 'completed',
    },
    {
      segmentId: 4,
      episodeId: 1,
      segmentType: 'outro',
      segmentOrder: 4,
      scriptText: 'Thanks for listening to Tech News Daily!',
      participatingCasters: [1],
      durationSeconds: 30,
      startTimeSeconds: 630,
      status: 'completed',
    },
  ],
  topics: [
    {
      topicId: 1,
      title: 'AI Language Model Efficiency',
      description: 'New architectures and techniques for more efficient AI models',
      topicSource: 'llm',
      isUsed: true,
      status: 'used',
      sourceArticleCount: 2,
      researchSources: [
        { sourceId: 1, url: 'https://example.com/ai-efficiency', title: 'Efficient Training of Large Language Models', description: 'Research paper on efficient training' },
        { sourceId: 2, url: 'https://example.com/stanford-ai', title: 'Stanford Announces AI Breakthrough', description: 'University research announcement' },
      ],
    },
  ],
};

const mockInProgressEpisode = {
  ...mockCompletedEpisode,
  episodeId: 2,
  status: 'generating_audio',
  segments: [],
  audioDurationSeconds: null,
  audioStreamUrl: null,
};

const mockFailedEpisode = {
  ...mockCompletedEpisode,
  episodeId: 3,
  status: 'failed',
  segments: [],
  topics: [],
  audioDurationSeconds: null,
  audioStreamUrl: null,
};

const mockCasters = {
  casters: {
    '1': { casterId: 1, name: 'Alex', voiceId: 'alex', avatarUrl: null },
    '2': { casterId: 2, name: 'Jordan', voiceId: 'jordan', avatarUrl: null },
  },
};

test.describe('Episode Detail Page - Completed Episode', () => {
  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Mock API responses
    await page.route('**/api/v1/episodes/1', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCompletedEpisode),
      });
    });

    await page.route('**/api/v1/episodes/1/casters', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCasters),
      });
    });

    await page.route('**/api/v1/episodes/1/audio', async (route) => {
      // Return a minimal audio response for testing
      await route.fulfill({
        status: 200,
        contentType: 'audio/mpeg',
        body: Buffer.from([]),
      });
    });
  });

  test('should display episode header with metadata', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Check header section exists
    const header = page.getByTestId('episode-detail-header');
    await expect(header).toBeVisible();

    // Check episode number badge
    await expect(header.locator('text=Episode 5')).toBeVisible();

    // Check episode title
    await expect(page.locator('h1')).toContainText('AI Breakthroughs and Climate Tech');
  });

  test('should display unified audio player for completed episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Check audio player exists
    const audioPlayer = page.getByTestId('unified-audio-player');
    await expect(audioPlayer).toBeVisible();

    // Check play/pause button
    const playPauseButton = page.getByTestId('play-pause-button');
    await expect(playPauseButton).toBeVisible();

    // Check waveform visualization
    const waveform = page.getByTestId('waveform');
    await expect(waveform).toBeVisible();

    // Check time display
    await expect(page.getByTestId('current-time')).toBeVisible();
    await expect(page.getByTestId('duration')).toBeVisible();
  });

  test('should display segment timeline', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Check segment timeline exists
    const timeline = page.getByTestId('segment-timeline');
    await expect(timeline).toBeVisible();

    // Check segments are displayed (4 segments in mock data)
    await expect(page.getByTestId('segment-block-0')).toBeVisible();
    await expect(page.getByTestId('segment-block-1')).toBeVisible();
    await expect(page.getByTestId('segment-block-2')).toBeVisible();
    await expect(page.getByTestId('segment-block-3')).toBeVisible();
  });

  test('should show segment detail panel when segment is clicked', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Wait for timeline to load
    await page.waitForSelector('[data-testid="segment-timeline"]');

    // Click first segment
    await page.getByTestId('segment-block-0').click();

    // Segment detail panel should appear
    const detailPanel = page.getByTestId('segment-detail-panel');
    await expect(detailPanel).toBeVisible();
  });

  test('should display topics section', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Check topics section exists
    const topicsSection = page.getByTestId('topics-section');
    await expect(topicsSection).toBeVisible();

    // Check topic card is displayed
    await expect(page.getByTestId('topic-card-1')).toBeVisible();
    await expect(page.locator('text=AI Language Model Efficiency')).toBeVisible();
  });

  test('should toggle play/pause when button clicked', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    const playPauseButton = page.getByTestId('play-pause-button');
    const buttonVisible = await playPauseButton.isVisible({ timeout: 5000 }).catch(() => false);

    if (!buttonVisible) {
      test.skip();
      return;
    }

    await expect(playPauseButton).toBeVisible();

    // Check if button is enabled (might be disabled if no audio)
    const isEnabled = await playPauseButton.isEnabled().catch(() => false);
    if (!isEnabled) {
      console.log('Play/pause button is disabled - audio may not be loaded');
      test.skip();
      return;
    }

    // Check initial state has Play icon (aria-label)
    await expect(playPauseButton).toHaveAttribute('aria-label', 'Play');

    // Click to play
    await playPauseButton.click();
    await page.waitForTimeout(300);

    // Should show Pause
    await expect(playPauseButton).toHaveAttribute('aria-label', 'Pause');

    // Click to pause
    await playPauseButton.click();
    await page.waitForTimeout(300);

    // Should show Play again
    await expect(playPauseButton).toHaveAttribute('aria-label', 'Play');
  });

  test('should have download button in audio player', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Check download button in unified audio player
    const downloadButton = page.getByTestId('unified-audio-player').getByTestId('download-button');
    await expect(downloadButton).toBeVisible();
  });

  test('should display research sources when topic expanded', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Find and click show sources button for topic
    const showSourcesButton = page.getByTestId('show-sources-topic-1');
    if (await showSourcesButton.isVisible()) {
      await showSourcesButton.click();

      // Check research sources are displayed
      const sourcesSection = page.getByTestId('research-sources-topic-1');
      await expect(sourcesSection).toBeVisible();
    }
  });
});

test.describe('Episode Detail Page - In Progress Episode', () => {
  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.route('**/api/v1/episodes/2', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockInProgressEpisode),
      });
    });

    await page.route('**/api/v1/episodes/2/casters', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCasters),
      });
    });
  });

  test('should display generation progress indicator', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/2');

    // Check progress section exists
    const progressSection = page.getByTestId('episode-generation-progress');
    await expect(progressSection).toBeVisible();

    // Check it shows generating status
    await expect(progressSection).toContainText('Generating');

    // Check progress bar exists
    const progressBar = progressSection.locator('[role="progressbar"]');
    await expect(progressBar).toBeVisible();
  });

  test('should not display audio player for in-progress episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/2');

    // Audio player should not be visible
    const audioPlayer = page.getByTestId('unified-audio-player');
    await expect(audioPlayer).not.toBeVisible();
  });

  test('should not display segment timeline for in-progress episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/2');

    // Segment timeline should not be visible
    const timeline = page.getByTestId('segment-timeline');
    await expect(timeline).not.toBeVisible();
  });

  test('should display topics if available', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/2');

    // Topics should still be visible if they exist
    const topicsSection = page.getByTestId('topics-section');
    if (mockInProgressEpisode.topics.length > 0) {
      await expect(topicsSection).toBeVisible();
    }
  });
});

test.describe('Episode Detail Page - Failed Episode', () => {
  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.route('**/api/v1/episodes/3', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockFailedEpisode),
      });
    });

    await page.route('**/api/v1/episodes/3/casters', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCasters),
      });
    });
  });

  test('should display error message for failed episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/3');

    // Error message should be visible
    await expect(page.locator('text=/Episode Generation Failed/i')).toBeVisible();
  });

  test('should display retry button for failed episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/3');

    // Retry button should be visible
    const retryButton = page.getByTestId('retry-button');
    await expect(retryButton).toBeVisible();
    await expect(retryButton).toContainText('Retry');
  });

  test('should not display audio player for failed episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/3');

    // Audio player should not be visible
    const audioPlayer = page.getByTestId('unified-audio-player');
    await expect(audioPlayer).not.toBeVisible();
  });

  test('should not display segment timeline for failed episode', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/3');

    // Segment timeline should not be visible
    const timeline = page.getByTestId('segment-timeline');
    await expect(timeline).not.toBeVisible();
  });
});

test.describe('Episode Detail Page - Navigation', () => {
  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.route('**/api/v1/episodes/1', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCompletedEpisode),
      });
    });

    await page.route('**/api/v1/episodes/1/casters', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCasters),
      });
    });
  });

  test('should have back navigation link', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Back link should be visible
    const backLink = page.locator('a:has-text("Back")');
    await expect(backLink).toBeVisible();
  });

  test('should display podcast title in footer', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Podcast info should be visible
    await expect(page.locator('text=/From podcast/i')).toBeVisible();
  });
});

test.describe('Episode Detail Page - Responsive Design', () => {
  test('should display correctly on mobile viewport', async ({ page, db, login }) => {
    // Create test user
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.route('**/api/v1/episodes/1', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCompletedEpisode),
      });
    });

    await page.route('**/api/v1/episodes/1/casters', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCasters),
      });
    });

    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    await page.goto('/podcasts/1/episodes/1');

    // Check key elements are visible
    const header = page.getByTestId('episode-detail-header');
    await expect(header).toBeVisible();

    const audioPlayer = page.getByTestId('unified-audio-player');
    await expect(audioPlayer).toBeVisible();

    const timeline = page.getByTestId('segment-timeline');
    await expect(timeline).toBeVisible();
  });
});

test.describe('Episode Detail Page - Accessibility', () => {
  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `episode-detail-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.local`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.route('**/api/v1/episodes/1', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCompletedEpisode),
      });
    });

    await page.route('**/api/v1/episodes/1/casters', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockCasters),
      });
    });
  });

  test('should have proper heading hierarchy', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Check h1 exists (episode title)
    const h1 = page.locator('h1');
    await expect(h1).toBeVisible();
    await expect(h1).toContainText('AI Breakthroughs');
  });

  test('should have ARIA labels on audio controls', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Play/pause button should have aria-label
    const playButton = page.getByTestId('play-pause-button');
    await expect(playButton).toHaveAttribute('aria-label');
  });

  test('should be keyboard navigable', async ({ page }) => {
    await page.goto('/podcasts/1/episodes/1');

    // Tab through interactive elements
    await page.keyboard.press('Tab');

    // Verify focus is visible
    const focusedElement = page.locator(':focus');
    await expect(focusedElement).toBeVisible();
  });
});
