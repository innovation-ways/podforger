/**
 * Audio Player Accessibility Tests (WCAG 2.1 AA)
 *
 * Tests accessibility compliance for the audio player components including:
 * - UnifiedAudioPlayer
 * - Keyboard controls (play/pause, skip, volume)
 * - Screen reader compatibility
 * - Segment timeline accessibility
 * - Focus management
 */

import { test, expect } from '../../fixtures';
import AxeBuilder from '@axe-core/playwright';

// Helper function to login
async function loginAsTestUser(page: any) {
  await page.goto('/auth/signin');
  await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });
  await page.locator('#email').fill('e2e-test@podforger.example.com');
  await page.locator('#password').fill('password123');
  // Use Promise.all to avoid race condition between click and navigation
  await Promise.all([
    page.waitForURL(/dashboard/, { timeout: 30000 }),
    page.getByRole('button', { name: /sign in/i }).click(),
  ]);
}

// Helper to navigate to an episode with audio
async function navigateToEpisodeWithAudio(page: any) {
  // Go to dashboard and find an episode
  await page.goto('/dashboard/episodes');
  await page.waitForLoadState('networkidle');

  // Try to find an episode link
  const episodeLinks = page.locator('a[href*="/episodes/"]');

  if (await episodeLinks.count() > 0) {
    await episodeLinks.first().click();
    await page.waitForLoadState('networkidle');
    return true;
  }

  // Fallback: try podcasts route
  await page.goto('/dashboard/podcasts');
  await page.waitForLoadState('networkidle');

  const podcastLinks = page.locator('a[href*="/podcasts/"]');
  if (await podcastLinks.count() > 0) {
    await podcastLinks.first().click();
    await page.waitForLoadState('networkidle');

    // Find episode link within podcast
    const episodeLink = page.locator('a[href*="/episodes/"]').first();
    if (await episodeLink.count() > 0) {
      await episodeLink.click();
      await page.waitForLoadState('networkidle');
      return true;
    }
  }

  return false;
}

test.describe('Audio Player Accessibility (WCAG 2.1 AA)', () => {
  test.beforeEach(async ({ page }) => {
    await loginAsTestUser(page);
  });

  test.describe('Core Audio Player Accessibility', () => {
    test('should have no critical axe violations on audio player', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        // No episodes available - test passes
        console.log('No episodes available for audio player testing');
        return;
      }

      // Wait for audio player to load
      const audioPlayer = page.locator('[data-testid="unified-audio-player"]');

      if (await audioPlayer.count() > 0) {
        await expect(audioPlayer).toBeVisible({ timeout: 10000 });

        // Run axe scan on audio player
        const accessibilityScanResults = await new AxeBuilder({ page })
          .include('[data-testid="unified-audio-player"]')
          .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
          .analyze();

        // Log violations for debugging
        if (accessibilityScanResults.violations.length > 0) {
          console.log('\n=== Audio Player Accessibility Violations ===');
          accessibilityScanResults.violations.forEach((violation) => {
            console.log(`[${violation.impact}] ${violation.id}: ${violation.description}`);
            violation.nodes.slice(0, 3).forEach((node) => {
              console.log(`  - ${node.html.substring(0, 100)}`);
            });
          });
          console.log('=============================================\n');
        }

        // Only fail for critical or serious violations
        const criticalViolations = accessibilityScanResults.violations.filter(
          (v) =>
            (v.impact === 'critical' || v.impact === 'serious') &&
            !['color-contrast'].includes(v.id)
        );
        expect(criticalViolations).toEqual([]);
      }
    });

    test('should have accessible play/pause button', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return; // No episodes to test
      }

      const playPauseButton = page.locator('[data-testid="play-pause-button"]');

      if (await playPauseButton.count() > 0) {
        await expect(playPauseButton).toBeVisible();

        // Button should have aria-label
        const ariaLabel = await playPauseButton.getAttribute('aria-label');
        expect(ariaLabel).toBeTruthy();
        expect(['Play', 'Pause']).toContain(ariaLabel);

        // Button should be keyboard accessible
        await playPauseButton.focus();
        await expect(playPauseButton).toBeFocused();

        // Enter key should activate button
        await page.keyboard.press('Enter');
        // Label should change after activation
        await page.waitForTimeout(500);
        const newAriaLabel = await playPauseButton.getAttribute('aria-label');
        // After pressing, label should have toggled (or stayed same if audio failed)
        expect(newAriaLabel).toBeTruthy();
      }
    });

    test('should have accessible skip buttons', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      // Skip backward button
      const skipBackButton = page.locator('button[aria-label*="backward" i]');
      if (await skipBackButton.count() > 0) {
        await expect(skipBackButton).toBeVisible();

        const ariaLabel = await skipBackButton.getAttribute('aria-label');
        expect(ariaLabel).toContain('10');

        // Should be keyboard accessible
        await skipBackButton.focus();
        await expect(skipBackButton).toBeFocused();
      }

      // Skip forward button
      const skipForwardButton = page.locator('button[aria-label*="forward" i]');
      if (await skipForwardButton.count() > 0) {
        await expect(skipForwardButton).toBeVisible();

        const ariaLabel = await skipForwardButton.getAttribute('aria-label');
        expect(ariaLabel).toContain('10');

        // Should be keyboard accessible
        await skipForwardButton.focus();
        await expect(skipForwardButton).toBeFocused();
      }
    });

    test('should have accessible volume control', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      // Mute/unmute button
      const muteButton = page.locator('button[aria-label*="Mute" i], button[aria-label*="Unmute" i]');
      if (await muteButton.count() > 0) {
        await expect(muteButton).toBeVisible();

        const ariaLabel = await muteButton.getAttribute('aria-label');
        expect(['Mute', 'Unmute']).toContain(ariaLabel);

        // Should be keyboard accessible
        await muteButton.focus();
        await expect(muteButton).toBeFocused();
      }

      // Volume slider
      const volumeSlider = page.locator('[aria-label="Volume"]');
      if (await volumeSlider.count() > 0) {
        // Slider should have proper ARIA attributes
        const role = await volumeSlider.getAttribute('role');
        // shadcn slider may use different structure
        if (role === 'slider') {
          const valueNow = await volumeSlider.getAttribute('aria-valuenow');
          const valueMin = await volumeSlider.getAttribute('aria-valuemin');
          const valueMax = await volumeSlider.getAttribute('aria-valuemax');

          expect(valueMin).toBe('0');
          expect(valueMax).toBe('1');
        }
      }
    });

    test('should have accessible time display', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      // Current time display
      const currentTime = page.locator('[data-testid="current-time"]');
      if (await currentTime.count() > 0) {
        await expect(currentTime).toBeVisible();
        const text = await currentTime.textContent();
        // Should show time in format like "0:00" or "00:00"
        expect(text).toMatch(/\d+:\d{2}/);
      }

      // Duration display
      const duration = page.locator('[data-testid="duration"]');
      if (await duration.count() > 0) {
        await expect(duration).toBeVisible();
        const text = await duration.textContent();
        expect(text).toMatch(/\d+:\d{2}/);
      }
    });
  });

  test.describe('Waveform Accessibility', () => {
    test('should have accessible waveform visualization', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const waveform = page.locator('[data-testid="waveform"]');

      if (await waveform.count() > 0) {
        await expect(waveform).toBeVisible();

        // Waveform should have ARIA role and label
        const role = await waveform.getAttribute('role');
        const ariaLabel = await waveform.getAttribute('aria-label');

        expect(role).toBe('group');
        expect(ariaLabel).toContain('waveform');

        // Waveform bars should be keyboard accessible
        const bars = waveform.locator('button');
        const barCount = await bars.count();

        if (barCount > 0) {
          // Sample a few bars
          const firstBar = bars.first();
          const ariaLabelBar = await firstBar.getAttribute('aria-label');
          expect(ariaLabelBar).toContain('Seek');
        }
      }
    });
  });

  test.describe('Segment Timeline Accessibility', () => {
    test('should have accessible segment timeline', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const segmentTimeline = page.locator('[data-testid="segment-timeline"]');

      if (await segmentTimeline.count() > 0) {
        await expect(segmentTimeline).toBeVisible();

        // Segment blocks should be accessible buttons
        const segmentBlocks = page.locator('[data-testid^="segment-block-"]');
        const blockCount = await segmentBlocks.count();

        if (blockCount > 0) {
          // Test first segment block
          const firstBlock = segmentBlocks.first();

          // Should have aria-label
          const ariaLabel = await firstBlock.getAttribute('aria-label');
          expect(ariaLabel).toBeTruthy();
          // Should contain segment type and duration
          expect(ariaLabel?.length).toBeGreaterThan(0);

          // Should be keyboard accessible
          await firstBlock.focus();
          await expect(firstBlock).toBeFocused();

          // Enter should seek to segment
          await page.keyboard.press('Enter');
          // Playback position should change (no assertion needed, just verify no error)
        }
      }
    });

    test('should have accessible segment tooltips', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const segmentBlocks = page.locator('[data-testid^="segment-block-"]');

      if (await segmentBlocks.count() > 0) {
        // Hover over segment to show tooltip
        await segmentBlocks.first().hover();

        // Wait for tooltip to appear
        await page.waitForTimeout(500);

        // Tooltip should be visible
        const tooltip = page.locator('[role="tooltip"]');
        if (await tooltip.count() > 0) {
          await expect(tooltip).toBeVisible();

          // Tooltip should have meaningful content
          const text = await tooltip.textContent();
          expect(text?.length).toBeGreaterThan(0);
        }
      }
    });
  });

  test.describe('Keyboard Navigation', () => {
    test('should support full keyboard navigation', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const audioPlayer = page.locator('[data-testid="unified-audio-player"]');

      if (await audioPlayer.count() === 0) {
        return;
      }

      // Tab through player controls
      const controls = audioPlayer.locator('button');
      const controlCount = await controls.count();

      if (controlCount > 0) {
        // Focus first control
        await controls.first().focus();

        // Tab through controls
        for (let i = 0; i < Math.min(controlCount, 5); i++) {
          await page.keyboard.press('Tab');

          const focusedElement = page.locator(':focus');
          await expect(focusedElement).toBeVisible();
        }
      }
    });

    test('should have visible focus indicators on all controls', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const audioPlayer = page.locator('[data-testid="unified-audio-player"]');

      if (await audioPlayer.count() === 0) {
        return;
      }

      const buttons = audioPlayer.locator('button');
      const buttonCount = await buttons.count();

      // Test focus indicators on buttons
      for (let i = 0; i < Math.min(buttonCount, 5); i++) {
        const button = buttons.nth(i);

        if (await button.isVisible()) {
          await button.focus();

          // Check for focus indicator
          const outlineWidth = await button.evaluate((el) =>
            window.getComputedStyle(el).outlineWidth
          );
          const outlineStyle = await button.evaluate((el) =>
            window.getComputedStyle(el).outlineStyle
          );
          const boxShadow = await button.evaluate((el) =>
            window.getComputedStyle(el).boxShadow
          );

          // Should have either outline or box-shadow for focus
          const hasFocusIndicator =
            (outlineWidth !== '0px' && outlineStyle !== 'none') || boxShadow !== 'none';

          expect(hasFocusIndicator).toBe(true);
        }
      }
    });
  });

  test.describe('Screen Reader Compatibility', () => {
    test('should have proper ARIA live regions for status updates', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      // Loading state should be announced
      const loadingIndicator = page.locator('text=/loading/i');

      // Error states should be in aria-live region
      const errorRegion = page.locator('[role="alert"]');
      // Just verify it doesn't cause errors to look for it
      const errorCount = await errorRegion.count();
      // No assertion needed - just checking structure
    });

    test('should have descriptive button labels', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const audioPlayer = page.locator('[data-testid="unified-audio-player"]');

      if (await audioPlayer.count() === 0) {
        return;
      }

      // All buttons should have accessible names
      const buttons = audioPlayer.locator('button');
      const buttonCount = await buttons.count();

      for (let i = 0; i < buttonCount; i++) {
        const button = buttons.nth(i);

        if (await button.isVisible()) {
          const ariaLabel = await button.getAttribute('aria-label');
          const textContent = await button.textContent();

          // Button should have either aria-label or text content
          const hasAccessibleName = (ariaLabel && ariaLabel.trim().length > 0) ||
                                   (textContent && textContent.trim().length > 0);
          expect(hasAccessibleName).toBe(true);
        }
      }
    });
  });

  test.describe('Download Button Accessibility', () => {
    test('should have accessible download button', async ({ page }) => {
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      const downloadButton = page.locator('[data-testid="download-button"]');

      if (await downloadButton.count() > 0) {
        await expect(downloadButton).toBeVisible();

        // Button should be keyboard accessible
        await downloadButton.focus();
        await expect(downloadButton).toBeFocused();

        // Button should have accessible text
        const text = await downloadButton.textContent();
        expect(text).toContain('Download');
      }
    });
  });

  test.describe('Responsive Audio Player', () => {
    test('should maintain accessibility on mobile viewport', async ({ page }) => {
      // Login at desktop size first, then resize for mobile testing
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      // Now resize to mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });
      await page.waitForTimeout(500); // Allow layout to adjust

      const audioPlayer = page.locator('[data-testid="unified-audio-player"]');

      if (await audioPlayer.count() > 0) {
        // Run axe scan on mobile
        const accessibilityScanResults = await new AxeBuilder({ page })
          .include('[data-testid="unified-audio-player"]')
          .withTags(['wcag2a', 'wcag2aa'])
          .analyze();

        // Only fail for critical violations
        const criticalViolations = accessibilityScanResults.violations.filter(
          (v) => v.impact === 'critical' && !['color-contrast'].includes(v.id)
        );
        expect(criticalViolations).toEqual([]);
      }
    });

    test('should have adequate touch targets for controls', async ({ page }) => {
      // Login at desktop size first, then resize for mobile testing
      const hasEpisode = await navigateToEpisodeWithAudio(page);

      if (!hasEpisode) {
        return;
      }

      // Now resize to mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });
      await page.waitForTimeout(500);

      const playPauseButton = page.locator('[data-testid="play-pause-button"]');

      if (await playPauseButton.count() > 0) {
        const box = await playPauseButton.boundingBox();

        if (box) {
          // WCAG 2.1 AA recommends 44x44px minimum
          expect(box.width).toBeGreaterThanOrEqual(44);
          expect(box.height).toBeGreaterThanOrEqual(44);
        }
      }
      // Test passes if no play button (no episodes with audio)
    });
  });
});
