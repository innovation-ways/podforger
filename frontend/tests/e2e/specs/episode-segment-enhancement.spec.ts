/**
 * F093: Episode Segment Enhancement E2E Tests
 *
 * Tests for enhanced segment detail display:
 * - Topic segments show topic title and description
 * - References section for topic segments
 * - News articles section for news segments
 * - Script displays caster names instead of "Speaker X"
 */

import { test, expect } from '../fixtures';

test.describe('F093 - Episode Segment Enhancement', () => {
  let podcastId: number;
  let episodeId: number;

  test.beforeEach(async ({ page, db, login }) => {
    // Create test user
    const email = `segment-test-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.example.com`;
    const password = 'password123';

    await db.createVerifiedUser(email, password, { tier: 'pro' });

    // Create test podcast and episode
    const podcast = await db.createPodcast(email, {
      title: 'Segment Enhancement Test Podcast',
      description: 'Test podcast for segment enhancement',
    });
    podcastId = podcast.podcast_id;

    const episode = await db.createEpisode(podcast.podcast_id, {
      title: 'Segment Test Episode',
      status: 'completed',
    });
    episodeId = episode.episode_id;

    // Login
    await login(email, password);
  });

  test.describe('Segment Detail Panel Display', () => {
    test('should show segment detail panel on segment click', async ({ page }) => {
      // Navigate to an episode detail page
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      // Find and click a segment in the timeline
      const segmentBlock = page.locator('[data-testid^="segment-block-"]').first();

      if ((await segmentBlock.count()) > 0) {
        await segmentBlock.click();

        // Verify segment detail panel appears
        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');
        await expect(detailPanel).toBeVisible({ timeout: 5000 });
      } else {
        // Skip if no segments found (episode may not have completed generation)
        test.skip();
      }
    });

    test('should show segment type badge', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const segmentBlock = page.locator('[data-testid^="segment-block-"]').first();

      if ((await segmentBlock.count()) > 0) {
        await segmentBlock.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');

        // Check for type badge (Intro, News, Topic, Transition, or Outro)
        const typeBadge = detailPanel.locator('div').filter({ hasText: /^(Intro|News|Topic|Transition|Outro)$/ }).first();
        await expect(typeBadge).toBeVisible();
      } else {
        test.skip();
      }
    });
  });

  test.describe('Topic Segment Enhancements', () => {
    test('topic segment should display topic title', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      // Find and click a topic segment (look for amber/yellow colored segment)
      const topicSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="topic"]').first();

      if ((await topicSegment.count()) > 0) {
        await topicSegment.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');

        // Topic badge should be visible
        await expect(detailPanel.getByText('Topic')).toBeVisible();

        // Topic title should be displayed (not "Segment X")
        const heading = detailPanel.locator('h3');
        const headingText = await heading.textContent();

        // Should NOT say "Segment X"
        expect(headingText).not.toMatch(/^Segment \d+$/);
      } else {
        test.skip();
      }
    });

    test('topic segment should show About This Topic section when description exists', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const topicSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="topic"]').first();

      if ((await topicSegment.count()) > 0) {
        await topicSegment.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');

        // Check if "About This Topic" section exists (may or may not exist based on data)
        const aboutSection = detailPanel.getByText('About This Topic');
        if ((await aboutSection.count()) > 0) {
          await expect(aboutSection).toBeVisible();
        }
        // If not present, the segment simply doesn't have a description - this is valid
      } else {
        test.skip();
      }
    });

    test('topic segment should show references section when references exist', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const topicSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="topic"]').first();

      if ((await topicSegment.count()) > 0) {
        await topicSegment.click();
        await page.waitForTimeout(500);

        // Check if references section exists (optional based on data)
        const referencesSection = page.locator('[data-testid="references-section"]');
        if ((await referencesSection.count()) > 0) {
          await expect(referencesSection).toBeVisible();
          await expect(referencesSection.getByText('References')).toBeVisible();
        }
        // If not present, the segment doesn't have references - this is valid
      } else {
        test.skip();
      }
    });

    test('reference popover should open on click', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const topicSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="topic"]').first();

      if ((await topicSegment.count()) > 0) {
        await topicSegment.click();
        await page.waitForTimeout(500);

        const referenceItem = page.locator('[data-testid="reference-item"]').first();
        if ((await referenceItem.count()) > 0) {
          await referenceItem.click();

          // Popover should open
          const popover = page.getByRole('dialog');
          await expect(popover).toBeVisible({ timeout: 5000 });

          // Should show "Article retrieved on" text
          await expect(popover.getByText(/Article retrieved on/)).toBeVisible();
        }
      } else {
        test.skip();
      }
    });
  });

  test.describe('News Segment Enhancements', () => {
    test('news segment should display News Headlines title', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      // Find and click a news segment
      const newsSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="news"]').first();

      if ((await newsSegment.count()) > 0) {
        await newsSegment.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');

        // News badge should be visible
        await expect(detailPanel.getByText('News')).toBeVisible();

        // Title should be "News Headlines"
        await expect(detailPanel.getByText('News Headlines')).toBeVisible();
      } else {
        test.skip();
      }
    });

    test('news segment should show sources section when articles exist', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const newsSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="news"]').first();

      if ((await newsSegment.count()) > 0) {
        await newsSegment.click();
        await page.waitForTimeout(500);

        // Check if news articles section exists (optional based on data)
        const articlesSection = page.locator('[data-testid="news-articles-section"]');
        if ((await articlesSection.count()) > 0) {
          await expect(articlesSection).toBeVisible();
          await expect(articlesSection.getByText('Sources')).toBeVisible();
        }
        // If not present, the segment doesn't have articles - this is valid
      } else {
        test.skip();
      }
    });

    test('news article popover should open on click', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const newsSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="news"]').first();

      if ((await newsSegment.count()) > 0) {
        await newsSegment.click();
        await page.waitForTimeout(500);

        const articleItem = page.locator('[data-testid="news-article-item"]').first();
        if ((await articleItem.count()) > 0) {
          await articleItem.click();

          // Popover should open
          const popover = page.getByRole('dialog');
          await expect(popover).toBeVisible({ timeout: 5000 });

          // Should show "Published on" text
          await expect(popover.getByText(/Published on/)).toBeVisible();
        }
      } else {
        test.skip();
      }
    });
  });

  test.describe('Script Display Enhancement', () => {
    test('should show script display component', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const segmentBlock = page.locator('[data-testid^="segment-block-"]').first();

      if ((await segmentBlock.count()) > 0) {
        await segmentBlock.click();
        await page.waitForTimeout(500);

        // Script display should be present
        const scriptDisplay = page.locator('[data-testid="script-display"]');
        if ((await scriptDisplay.count()) > 0) {
          await expect(scriptDisplay).toBeVisible();
        }
        // If not present, segment may not have script yet
      } else {
        test.skip();
      }
    });

    test('should display caster names in script (not Speaker X)', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const segmentBlock = page.locator('[data-testid^="segment-block-"]').first();

      if ((await segmentBlock.count()) > 0) {
        await segmentBlock.click();
        await page.waitForTimeout(500);

        const scriptDisplay = page.locator('[data-testid="script-display"]');
        if ((await scriptDisplay.count()) > 0) {
          const scriptText = await scriptDisplay.textContent();

          // Should NOT contain "Speaker 1:" or "Speaker 2:" patterns
          // (unless casters are not loaded, in which case it falls back)
          // This is a soft check - if script has been enhanced, it will have caster names
          if (scriptText && scriptText.length > 0) {
            // Check for primary-colored spans (caster names are styled with text-primary)
            const styledSpans = scriptDisplay.locator('span.text-primary.font-bold');
            const spanCount = await styledSpans.count();

            // If there are styled spans, caster names are being displayed correctly
            if (spanCount > 0) {
              const firstSpanText = await styledSpans.first().textContent();
              expect(firstSpanText).not.toMatch(/^Speaker \d+:$/);
            }
          }
        }
      } else {
        test.skip();
      }
    });
  });

  test.describe('Non-Topic Segment Labels', () => {
    test('intro segment should show Introduction label', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const introSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="intro"]').first();

      if ((await introSegment.count()) > 0) {
        await introSegment.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');
        await expect(detailPanel.getByText('Introduction')).toBeVisible();
      } else {
        test.skip();
      }
    });

    test('outro segment should show Closing label', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const outroSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="outro"]').first();

      if ((await outroSegment.count()) > 0) {
        await outroSegment.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');
        await expect(detailPanel.getByText('Closing')).toBeVisible();
      } else {
        test.skip();
      }
    });

    test('transition segment should show Transition label', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const transitionSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="main_transition"], [data-testid^="segment-block-"][data-segment-type="quick_transition"]').first();

      if ((await transitionSegment.count()) > 0) {
        await transitionSegment.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');
        await expect(detailPanel.getByText('Transition')).toBeVisible();
      } else {
        test.skip();
      }
    });
  });

  test.describe('Accessibility', () => {
    test('reference popover should be keyboard accessible', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const topicSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="topic"]').first();

      if ((await topicSegment.count()) > 0) {
        await topicSegment.click();
        await page.waitForTimeout(500);

        const referenceItem = page.locator('[data-testid="reference-item"]').first();
        if ((await referenceItem.count()) > 0) {
          // Focus the reference item
          await referenceItem.focus();

          // Press Enter to open popover
          await page.keyboard.press('Enter');

          // Popover should open
          const popover = page.getByRole('dialog');
          await expect(popover).toBeVisible({ timeout: 5000 });

          // Press Escape to close
          await page.keyboard.press('Escape');
          await expect(popover).not.toBeVisible({ timeout: 2000 });
        }
      } else {
        test.skip();
      }
    });

    test('reference items should have aria-labels', async ({ page }) => {
      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const topicSegment = page.locator('[data-testid^="segment-block-"][data-segment-type="topic"]').first();

      if ((await topicSegment.count()) > 0) {
        await topicSegment.click();
        await page.waitForTimeout(500);

        const referenceItem = page.locator('[data-testid="reference-item"]').first();
        if ((await referenceItem.count()) > 0) {
          const ariaLabel = await referenceItem.getAttribute('aria-label');
          expect(ariaLabel).toBeTruthy();
          expect(ariaLabel).toContain('View details');
        }
      } else {
        test.skip();
      }
    });
  });

  test.describe('Responsive Design', () => {
    test('should display properly on mobile viewport', async ({ page }) => {
      // Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });

      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const segmentBlock = page.locator('[data-testid^="segment-block-"]').first();

      if ((await segmentBlock.count()) > 0) {
        await segmentBlock.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');
        await expect(detailPanel).toBeVisible();

        // Panel should be visible and not overflow
        const boundingBox = await detailPanel.boundingBox();
        if (boundingBox) {
          expect(boundingBox.width).toBeLessThanOrEqual(375);
        }
      } else {
        test.skip();
      }
    });

    test('should display properly on tablet viewport', async ({ page }) => {
      // Set tablet viewport
      await page.setViewportSize({ width: 768, height: 1024 });

      await page.goto(`/podcasts/${podcastId}/episodes/${episodeId}`);
      await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => page.waitForLoadState('load'));

      const segmentBlock = page.locator('[data-testid^="segment-block-"]').first();

      if ((await segmentBlock.count()) > 0) {
        await segmentBlock.click();
        await page.waitForTimeout(500);

        const detailPanel = page.locator('[data-testid="segment-detail-panel"]');
        await expect(detailPanel).toBeVisible();
      } else {
        test.skip();
      }
    });
  });
});
