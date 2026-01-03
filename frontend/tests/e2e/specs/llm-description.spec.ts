/**
 * E2E tests for F095: Podcast Generation Instructions (LLM Description)
 *
 * Tests:
 * - Advanced Settings collapsible in wizard Step 1
 * - Advanced Settings collapsible in podcast edit form
 * - AI instructions display in podcast detail view (owner only)
 * - Verification that public views don't show descriptionLlm
 */

import { test, expect } from '../fixtures';

test.describe('F095 - LLM Description / AI Generation Instructions', () => {
  test.describe('Wizard Step 1 - Advanced Settings', () => {
    test.beforeEach(async ({ page, login, db }) => {
      // Create and login as test user using fixture
      const email = `llm-desc-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await login(email, password);

      // Navigate to create podcast wizard
      await page.goto('/podcasts/new');
    });

    test('should display Advanced Settings section collapsed by default', async ({ page }) => {
      // Look for the Advanced Settings button
      const advancedSettingsButton = page.getByRole('button', { name: /advanced settings/i });
      await expect(advancedSettingsButton).toBeVisible();

      // AI Generation Instructions field should NOT be visible by default
      await expect(page.getByLabel(/ai generation instructions/i)).not.toBeVisible();
    });

    test('should expand Advanced Settings to show AI Generation Instructions', async ({ page }) => {
      // Click to expand
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // AI Generation Instructions field should now be visible
      await expect(page.getByLabel(/ai generation instructions/i)).toBeVisible();
    });

    test('should have character counter showing 0 / 5000', async ({ page }) => {
      // Expand Advanced Settings
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // Should show character counter
      await expect(page.getByText(/0.*\/.*5000/)).toBeVisible();
    });

    test('should update character counter when typing', async ({ page }) => {
      // Expand Advanced Settings
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // Type some text
      const textarea = page.getByLabel(/ai generation instructions/i);
      await textarea.fill('Test instructions for AI');

      // Character counter should update (24 chars)
      await expect(page.getByText(/24.*\/.*5000/)).toBeVisible();
    });

    test('should show info box explaining the field is private', async ({ page }) => {
      // Expand Advanced Settings
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // Info box should explain privacy
      await expect(page.getByText(/private instructions|only visible to you/i)).toBeVisible();
    });

    test('should have maxLength of 5000 on textarea', async ({ page }) => {
      // Expand Advanced Settings
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // Check maxLength attribute
      const textarea = page.getByLabel(/ai generation instructions/i);
      await expect(textarea).toHaveAttribute('maxLength', '5000');
    });

    test('should collapse when clicking Advanced Settings again', async ({ page }) => {
      const advancedSettingsButton = page.getByRole('button', { name: /advanced settings/i });

      // Expand
      await advancedSettingsButton.click();
      await expect(page.getByLabel(/ai generation instructions/i)).toBeVisible();

      // Collapse
      await advancedSettingsButton.click();
      await expect(page.getByLabel(/ai generation instructions/i)).not.toBeVisible();
    });
  });

  test.describe('Podcast Edit Form - Advanced Settings', () => {
    test.beforeEach(async ({ page, login, db }) => {
      // Create and login as test user using fixture
      const email = `llm-edit-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
      await login(email, password);

      // Create a test podcast with descriptionLlm
      const podcast = await db.createPodcast(user.id, {
        title: 'Test Podcast',
        description: 'A test podcast description',
        description_llm: 'Custom AI instructions for this podcast',
      });

      // Navigate to podcast edit page
      await page.goto(`/podcasts/${podcast.podcast_id}/settings`);
    });

    test('should display Advanced Settings section collapsed by default', async ({ page }) => {
      // Look for the Advanced Settings button
      const advancedSettingsButton = page.getByRole('button', { name: /advanced settings/i });
      await expect(advancedSettingsButton).toBeVisible();

      // AI Generation Instructions field should NOT be visible by default
      await expect(page.getByLabel(/ai generation instructions/i)).not.toBeVisible();
    });

    test('should expand and show existing descriptionLlm value', async ({ page }) => {
      // Click to expand
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // Should show the existing value
      const textarea = page.getByLabel(/ai generation instructions/i);
      await expect(textarea).toBeVisible();
      await expect(textarea).toHaveValue('Custom AI instructions for this podcast');
    });

    test('should show character counter with current length', async ({ page }) => {
      // Expand Advanced Settings
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // 'Custom AI instructions for this podcast' is 43 characters
      await expect(page.getByText(/43.*\/.*5000/)).toBeVisible();
    });
  });

  test.describe('Podcast Detail View - Owner Only Display', () => {
    let userId: number;

    test.beforeEach(async ({ page, login, db }) => {
      // Create and login as test user using fixture
      const email = `llm-detail-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });
      userId = user.id;
      await login(email, password);
    });

    test('should show AI instructions link when descriptionLlm exists', async ({ page, db }) => {
      // Create podcast with descriptionLlm
      const podcast = await db.createPodcast(userId, {
        title: 'Test Podcast',
        description: 'A test podcast description',
        description_llm: 'Custom AI generation instructions',
      });

      await page.goto(`/podcasts/${podcast.podcast_id}`);

      // Should show the AI instructions toggle/link
      await expect(page.getByTestId('ai-instructions-section')).toBeVisible();
      await expect(page.getByText(/ai generation instructions/i)).toBeVisible();
    });

    test('should NOT show AI instructions link when descriptionLlm is empty', async ({ page, db }) => {
      // Create podcast without descriptionLlm
      const podcast = await db.createPodcast(userId, {
        title: 'Test Podcast',
        description: 'A test podcast description',
        description_llm: null,
      });

      await page.goto(`/podcasts/${podcast.podcast_id}`);

      // Should NOT show AI instructions section
      await expect(page.getByTestId('ai-instructions-section')).not.toBeVisible();
    });

    test('should expand to show AI instructions content when clicked', async ({ page, db }) => {
      // Create podcast with descriptionLlm
      const podcast = await db.createPodcast(userId, {
        title: 'Test Podcast',
        description: 'A test podcast description',
        description_llm: 'Use a professional but friendly tone. Avoid jargon.',
      });

      await page.goto(`/podcasts/${podcast.podcast_id}`);

      // Click the AI instructions toggle
      await page.getByText(/ai generation instructions/i).click();

      // Should show the content
      await expect(page.getByText('Use a professional but friendly tone. Avoid jargon.')).toBeVisible();
    });
  });

  test.describe('Public Views - Field Exclusion', () => {
    test('should NOT show descriptionLlm in public library browse', async ({ page, login, db }) => {
      // Create user and podcast with descriptionLlm
      const email = `public-test-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });

      const podcast = await db.createPodcast(user.id, {
        title: 'Public Podcast',
        description: 'A publicly visible podcast',
        description_llm: 'Private AI instructions that should not be public',
        landing_page_eligible: true,
      });

      // Visit public library without login
      await page.goto('/library');

      // Should show public podcast
      await expect(page.getByText('Public Podcast')).toBeVisible();

      // Should NOT show any AI instructions text
      await expect(page.getByText(/ai generation instructions/i)).not.toBeVisible();
      await expect(page.getByTestId('ai-instructions-section')).not.toBeVisible();
    });

    test('should NOT show descriptionLlm in public podcast detail', async ({ page, db }) => {
      // Create user and public podcast with descriptionLlm
      const email = `public-detail-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      const user = await db.createVerifiedUser(email, password, { tier: 'pro' });

      const podcast = await db.createPodcast(user.id, {
        title: 'Public Podcast',
        description: 'A publicly visible podcast',
        description_llm: 'Private AI instructions',
        landing_page_eligible: true,
      });

      // Visit public podcast detail without login
      await page.goto(`/library/podcasts/${podcast.podcast_id}`);

      // Should show podcast info
      await expect(page.getByText('Public Podcast')).toBeVisible();

      // Should NOT show any AI instructions
      await expect(page.getByTestId('ai-instructions-section')).not.toBeVisible();
    });
  });

  test.describe('Dark Mode Compatibility', () => {
    test('should have proper contrast in dark mode', async ({ page, login, db }) => {
      // Create and login as test user
      const email = `dark-mode-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
      const password = 'password123';
      await db.createVerifiedUser(email, password, { tier: 'pro' });
      await login(email, password);

      await page.goto('/podcasts/new');

      // Enable dark mode
      await page.emulateMedia({ colorScheme: 'dark' });

      // Expand Advanced Settings
      await page.getByRole('button', { name: /advanced settings/i }).click();

      // Info box should be visible with appropriate styling
      const infoBox = page.locator('.bg-blue-950');
      await expect(infoBox).toBeVisible();

      // Textarea should be visible
      await expect(page.getByLabel(/ai generation instructions/i)).toBeVisible();
    });
  });
});
