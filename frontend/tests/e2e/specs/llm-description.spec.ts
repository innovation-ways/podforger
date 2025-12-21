/**
 * E2E tests for F095: Podcast Generation Instructions (LLM Description)
 *
 * Tests:
 * - Advanced Settings collapsible in wizard Step 1
 * - Advanced Settings collapsible in podcast edit form
 * - AI instructions display in podcast detail view (owner only)
 * - Verification that public views don't show descriptionLlm
 */

import { test, expect } from '@playwright/test';

test.describe('F095 - LLM Description / AI Generation Instructions', () => {
  test.describe('Wizard Step 1 - Advanced Settings', () => {
    test.beforeEach(async ({ page }) => {
      // Mock authentication
      await page.route('**/api/auth/session', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            user: { id: '1', email: 'test@example.com', name: 'Test User' },
            expires: new Date(Date.now() + 86400000).toISOString(),
          }),
        });
      });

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
    test.beforeEach(async ({ page }) => {
      // Mock authentication
      await page.route('**/api/auth/session', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            user: { id: '1', email: 'test@example.com', name: 'Test User' },
            expires: new Date(Date.now() + 86400000).toISOString(),
          }),
        });
      });

      // Mock podcast data
      await page.route('**/api/v1/podcasts/*', async (route) => {
        if (route.request().method() === 'GET') {
          await route.fulfill({
            status: 200,
            contentType: 'application/json',
            body: JSON.stringify({
              podcastId: 1,
              title: 'Test Podcast',
              description: 'A test podcast description',
              descriptionLlm: 'Custom AI instructions for this podcast',
              language: 'en',
              status: 'active',
              isActive: true,
              contentAreaIds: [1],
              hostCasterId: 1,
              guestCasterIds: [],
              targetDurationMinutes: 30,
              episodeFrequency: 'weekly',
            }),
          });
        } else {
          await route.continue();
        }
      });

      // Navigate to podcast edit page
      await page.goto('/podcasts/1/settings');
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
    test.beforeEach(async ({ page }) => {
      // Mock authentication
      await page.route('**/api/auth/session', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            user: { id: '1', email: 'test@example.com', name: 'Test User' },
            expires: new Date(Date.now() + 86400000).toISOString(),
          }),
        });
      });
    });

    test('should show AI instructions link when descriptionLlm exists', async ({ page }) => {
      // Mock podcast with descriptionLlm
      await page.route('**/api/v1/podcasts/*', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            podcastId: 1,
            title: 'Test Podcast',
            description: 'A test podcast description',
            descriptionLlm: 'Custom AI generation instructions',
            language: 'en',
            status: 'active',
            isActive: true,
          }),
        });
      });

      await page.goto('/podcasts/1');

      // Should show the AI instructions toggle/link
      await expect(page.getByTestId('ai-instructions-section')).toBeVisible();
      await expect(page.getByText(/ai generation instructions/i)).toBeVisible();
    });

    test('should NOT show AI instructions link when descriptionLlm is empty', async ({ page }) => {
      // Mock podcast without descriptionLlm
      await page.route('**/api/v1/podcasts/*', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            podcastId: 1,
            title: 'Test Podcast',
            description: 'A test podcast description',
            descriptionLlm: null,
            language: 'en',
            status: 'active',
            isActive: true,
          }),
        });
      });

      await page.goto('/podcasts/1');

      // Should NOT show AI instructions section
      await expect(page.getByTestId('ai-instructions-section')).not.toBeVisible();
    });

    test('should expand to show AI instructions content when clicked', async ({ page }) => {
      // Mock podcast with descriptionLlm
      await page.route('**/api/v1/podcasts/*', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            podcastId: 1,
            title: 'Test Podcast',
            description: 'A test podcast description',
            descriptionLlm: 'Use a professional but friendly tone. Avoid jargon.',
            language: 'en',
            status: 'active',
            isActive: true,
          }),
        });
      });

      await page.goto('/podcasts/1');

      // Click the AI instructions toggle
      await page.getByText(/ai generation instructions/i).click();

      // Should show the content
      await expect(page.getByText('Use a professional but friendly tone. Avoid jargon.')).toBeVisible();
    });
  });

  test.describe('Public Views - Field Exclusion', () => {
    test('should NOT show descriptionLlm in public library browse', async ({ page }) => {
      // Mock public podcasts list
      await page.route('**/api/v1/public/podcasts*', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            podcasts: [
              {
                id: 1,
                title: 'Public Podcast',
                description: 'A publicly visible podcast',
                // Note: descriptionLlm should NOT be in public API response
                coverImageUrl: null,
                subscriberCount: 10,
                episodeCount: 5,
                targetDurationMinutes: 30,
              },
            ],
            total: 1,
            limit: 20,
            offset: 0,
          }),
        });
      });

      await page.goto('/library');

      // Should show public podcast
      await expect(page.getByText('Public Podcast')).toBeVisible();

      // Should NOT show any AI instructions text
      await expect(page.getByText(/ai generation instructions/i)).not.toBeVisible();
      await expect(page.getByTestId('ai-instructions-section')).not.toBeVisible();
    });

    test('should NOT show descriptionLlm in public podcast detail', async ({ page }) => {
      // Mock public podcast detail
      await page.route('**/api/v1/public/podcasts/*', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            id: 1,
            title: 'Public Podcast',
            description: 'A publicly visible podcast',
            // Note: descriptionLlm should NOT be in public API response
            subscriberCount: 10,
            episodeCount: 5,
          }),
        });
      });

      await page.goto('/library/podcasts/1');

      // Should show podcast info
      await expect(page.getByText('Public Podcast')).toBeVisible();

      // Should NOT show any AI instructions
      await expect(page.getByTestId('ai-instructions-section')).not.toBeVisible();
    });
  });

  test.describe('Dark Mode Compatibility', () => {
    test('should have proper contrast in dark mode', async ({ page }) => {
      // Mock authentication
      await page.route('**/api/auth/session', async (route) => {
        await route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({
            user: { id: '1', email: 'test@example.com', name: 'Test User' },
            expires: new Date(Date.now() + 86400000).toISOString(),
          }),
        });
      });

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
