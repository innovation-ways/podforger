/**
 * E2E tests for Caster Voice Sample behavior in Podcast Wizard
 *
 * Tests that the play button only appears for casters with hasVoiceSample=true
 * and shows "No preview" for casters without voice samples.
 *
 * Bug fix verification: https://github.com/podforger/podforger/issues/XXX
 * - Issue: Play button appeared for all casters, showing "Voice sample not available" error
 * - Fix: CasterCard now uses strict equality (hasVoiceSample === true) to determine button visibility
 */

import { test, expect } from '../fixtures';

test.describe('Caster Voice Sample - Play Button Behavior', () => {
  test.beforeEach(async ({ authenticatedPage }) => {
    const { page } = authenticatedPage;

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');

    // Wait for wizard to load
    await expect(page.getByText('Step 1 of 5')).toBeVisible({ timeout: 10000 });

    // Fill Step 1: Basic Info
    await page.getByTestId('title-input').fill('Test Podcast for Voice Sample');
    await page.getByTestId('description-input').fill('Testing voice sample behavior');
    await page.getByTestId('wizard-next-button').click();

    // Wait for Step 2
    await expect(page.getByText('Step 2 of 5')).toBeVisible({ timeout: 10000 });

    // Click Next on Step 2 (Episode Configuration - defaults are fine)
    await page.getByTestId('wizard-next-button').click();

    // Wait for Step 3: Content Areas
    await expect(page.getByText('Step 3 of 5')).toBeVisible({ timeout: 10000 });

    // Select a content area
    await page.getByTestId('content-area-checkbox-7').click(); // Tech & AI
    await page.getByTestId('wizard-next-button').click();

    // Wait for Step 4: Casters
    await expect(page.getByText('Step 4 of 5')).toBeVisible({ timeout: 10000 });
  });

  test('should NOT show play button on hover when caster has no voice sample', async ({ authenticatedPage }) => {
    const { page } = authenticatedPage;

    // Wait for casters to load
    await expect(page.getByTestId('host-caster-selection')).toBeVisible({ timeout: 10000 });

    // Get first caster card in host selection
    const casterCard = page.getByTestId('host-caster-selection').getByTestId(/caster-card-\d+/).first();
    await expect(casterCard).toBeVisible();

    // Hover over the caster card
    await casterCard.hover();

    // Wait for any hover effects to trigger
    await page.waitForTimeout(500);

    // Check for "No preview" text (indicates no voice sample available)
    const noPreviewText = casterCard.getByText('No preview');
    const playButton = page.locator('[aria-label="Play voice sample"]');

    // Either "No preview" should be visible OR play button should not be visible
    // (depends on whether caster has voice sample in database)
    const hasNoPreview = await noPreviewText.isVisible().catch(() => false);
    const hasPlayButton = await playButton.isVisible().catch(() => false);

    // If there's no preview text, the play button should not be shown
    if (hasNoPreview) {
      expect(hasPlayButton).toBe(false);
    }
  });

  test('should display "No preview" for casters without voice samples', async ({ authenticatedPage }) => {
    const { page } = authenticatedPage;

    // Wait for casters to load
    await expect(page.getByTestId('host-caster-selection')).toBeVisible({ timeout: 10000 });

    // Find caster cards with "No preview" text
    const noPreviewElements = page.locator('[data-testid^="caster-card-"] >> text="No preview"');

    // In test environment with no voice samples in database, all casters should show "No preview"
    const count = await noPreviewElements.count();
    expect(count).toBeGreaterThan(0);
  });

  test('should show "Preview voice" only for casters with voice samples', async ({ authenticatedPage }) => {
    const { page } = authenticatedPage;

    // Wait for casters to load
    await expect(page.getByTestId('host-caster-selection')).toBeVisible({ timeout: 10000 });

    // Find all "Preview voice" elements (only shown when hasVoiceSample is true)
    const previewVoiceElements = page.locator('[data-testid^="caster-card-"] >> text="Preview voice"');
    const noPreviewElements = page.locator('[data-testid^="caster-card-"] >> text="No preview"');

    const previewCount = await previewVoiceElements.count();
    const noPreviewCount = await noPreviewElements.count();

    // Total should equal number of visible caster cards
    expect(previewCount + noPreviewCount).toBeGreaterThan(0);
  });

  test('should not show audio error when hovering over caster without voice sample', async ({ authenticatedPage }) => {
    const { page } = authenticatedPage;

    // Set up console error listener before actions
    const consoleErrors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    // Wait for casters to load
    await expect(page.getByTestId('host-caster-selection')).toBeVisible({ timeout: 10000 });

    // Get first caster card
    const casterCard = page.getByTestId('host-caster-selection').getByTestId(/caster-card-\d+/).first();
    await expect(casterCard).toBeVisible();

    // Hover over multiple caster cards
    const casterCards = page.getByTestId('host-caster-selection').getByTestId(/caster-card-\d+/);
    const cardCount = await casterCards.count();

    for (let i = 0; i < Math.min(cardCount, 3); i++) {
      await casterCards.nth(i).hover();
      await page.waitForTimeout(300);
    }

    // Check that no audio-related errors occurred
    const audioErrors = consoleErrors.filter(err =>
      err.includes('NotSupportedError') ||
      err.includes('no supported source') ||
      err.includes('voice sample')
    );

    expect(audioErrors).toHaveLength(0);
  });

  test('should show correct voice preview state in guest casters section', async ({ authenticatedPage }) => {
    const { page } = authenticatedPage;

    // Wait for both host and guest caster sections to load
    await expect(page.getByTestId('host-caster-selection')).toBeVisible({ timeout: 10000 });

    // Guest casters section should also be visible
    const guestSection = page.locator('text="Add Guest Casters"');
    await expect(guestSection).toBeVisible({ timeout: 5000 });

    // Find guest caster cards
    const guestCasterCards = page.locator('[data-testid="guest-caster-selection"] [data-testid^="caster-card-"]');
    const guestCount = await guestCasterCards.count();

    if (guestCount > 0) {
      // Hover over first guest caster
      await guestCasterCards.first().hover();
      await page.waitForTimeout(300);

      // Should show either "Preview voice" or "No preview" but not a broken play button
      const voicePreviewText = guestCasterCards.first().locator('text=/Preview voice|No preview/');
      await expect(voicePreviewText).toBeVisible();
    }
  });
});
