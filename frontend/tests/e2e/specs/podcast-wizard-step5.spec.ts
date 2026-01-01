/**
 * E2E tests for Podcast Wizard - Step 5: Review & Submit
 * Tests summary display, edit navigation, and form submission
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 5: Review & Submit', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step5-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // Fill Step 1
    await page.getByLabel('Title').fill('My Amazing Podcast');
    await page.getByLabel('Description').fill('This is an amazing podcast about technology and innovation');
    await page.getByLabel('Language').selectOption('en');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 2
    await page.getByLabel('Target Duration').fill('30');
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Day of Week').selectOption('1'); // Monday
    await page.getByLabel('Time of Day').fill('09:00');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 3
    await page.getByTestId('host-radio-1').check(); // Alex Thompson
    await page.getByTestId('guest-checkbox-2').check(); // Sarah Martinez
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 4
    await page.getByTestId('content-area-checkbox-1').check(); // Tech & AI
    await page.getByTestId('content-area-checkbox-2').check(); // Finance
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 5 (Review)
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();
  });

  test('should display review page with all sections', async ({ page }) => {
    // Should show review heading
    await expect(page.getByText('Review Your Podcast')).toBeVisible();

    // Should show all 4 summary sections
    await expect(page.getByTestId('review-section-basic-info')).toBeVisible();
    await expect(page.getByTestId('review-section-episode-config')).toBeVisible();
    await expect(page.getByTestId('review-section-casters')).toBeVisible();
    await expect(page.getByTestId('review-section-content-areas')).toBeVisible();
  });

  test('should display Step 1 (Basic Info) summary', async ({ page }) => {
    const section = page.getByTestId('review-section-basic-info');

    // Should show title
    await expect(section.getByText('My Amazing Podcast')).toBeVisible();

    // Should show description
    await expect(section.getByText(/amazing podcast about technology/i)).toBeVisible();

    // Should show language
    await expect(section.getByText('English')).toBeVisible();

    // Should show Edit button
    await expect(section.getByTestId('edit-basic-info')).toBeVisible();
  });

  test('should display Step 2 (Episode Config) summary', async ({ page }) => {
    const section = page.getByTestId('review-section-episode-config');

    // Should show duration
    await expect(section.getByText('30 minutes')).toBeVisible();

    // Should show frequency
    await expect(section.getByText('Weekly')).toBeVisible();

    // Should show schedule
    await expect(section.getByText(/monday.*09:00/i)).toBeVisible();

    // Should show segment mix
    await expect(section.getByText(/intro.*news.*topics.*outro/i)).toBeVisible();

    // Should show Edit button
    await expect(section.getByTestId('edit-episode-config')).toBeVisible();
  });

  test('should display Step 3 (Casters) summary', async ({ page }) => {
    const section = page.getByTestId('review-section-casters');

    // Should show host
    await expect(section.getByText('Host')).toBeVisible();
    await expect(section.getByText('Alex Thompson')).toBeVisible();

    // Should show guests
    await expect(section.getByText('Guests')).toBeVisible();
    await expect(section.getByText('Sarah Martinez')).toBeVisible();

    // Should show Edit button
    await expect(section.getByTestId('edit-casters')).toBeVisible();
  });

  test('should display Step 4 (Content Areas) summary', async ({ page }) => {
    const section = page.getByTestId('review-section-content-areas');

    // Should show selected content areas
    await expect(section.getByText('Tech & AI')).toBeVisible();
    await expect(section.getByText('Finance & Investing')).toBeVisible();

    // Should show Edit button
    await expect(section.getByTestId('edit-content-areas')).toBeVisible();
  });

  test('should navigate to Step 1 when Edit Basic Info is clicked', async ({ page }) => {
    // Click Edit button for Basic Info
    await page.getByTestId('edit-basic-info').click();

    // Should navigate to Step 1
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await expect(page.getByTestId('wizard-step-5')).not.toBeVisible();

    // Form data should be preserved
    await expect(page.getByLabel('Title')).toHaveValue('My Amazing Podcast');
  });

  test('should navigate to Step 2 when Edit Episode Config is clicked', async ({ page }) => {
    // Click Edit button
    await page.getByTestId('edit-episode-config').click();

    // Should navigate to Step 2
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-step-5')).not.toBeVisible();

    // Form data should be preserved
    await expect(page.getByLabel('Target Duration')).toHaveValue('30');
    await expect(page.getByLabel('Weekly')).toBeChecked();
  });

  test('should navigate to Step 3 when Edit Casters is clicked', async ({ page }) => {
    // Click Edit button
    await page.getByTestId('edit-casters').click();

    // Should navigate to Step 3
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-step-5')).not.toBeVisible();

    // Selections should be preserved
    await expect(page.getByTestId('host-radio-1')).toBeChecked();
    await expect(page.getByTestId('guest-checkbox-2')).toBeChecked();
  });

  test('should navigate to Step 4 when Edit Content Areas is clicked', async ({ page }) => {
    // Click Edit button
    await page.getByTestId('edit-content-areas').click();

    // Should navigate to Step 4
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    await expect(page.getByTestId('wizard-step-5')).not.toBeVisible();

    // Selections should be preserved
    await expect(page.getByTestId('content-area-checkbox-1')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-2')).toBeChecked();
  });

  test('should preserve form data when navigating back to review from edit', async ({ page }) => {
    // Edit Step 1
    await page.getByTestId('edit-basic-info').click();

    // Change title
    await page.getByLabel('Title').fill('Updated Podcast Title');

    // Navigate back to review
    await page.getByTestId('wizard-next-button').click(); // Step 2
    await page.getByTestId('wizard-next-button').click(); // Step 3
    await page.getByTestId('wizard-next-button').click(); // Step 4
    await page.getByTestId('wizard-next-button').click(); // Step 5

    // Review should show updated data
    const section = page.getByTestId('review-section-basic-info');
    await expect(section.getByText('Updated Podcast Title')).toBeVisible();
  });

  test('should display Create Podcast and Save as Draft buttons', async ({ page }) => {
    await expect(page.getByTestId('create-podcast-button')).toBeVisible();
    await expect(page.getByTestId('create-podcast-button')).toBeEnabled();

    await expect(page.getByTestId('save-draft-button')).toBeVisible();
    await expect(page.getByTestId('save-draft-button')).toBeEnabled();
  });

  test('should show loading state during submission', async ({ page }) => {
    const createButton = page.getByTestId('create-podcast-button');

    // Click Create Podcast
    await createButton.click();

    // Should show loading state (button disabled with spinner)
    await expect(createButton).toBeDisabled();
    await expect(page.getByTestId('submit-loading-spinner')).toBeVisible();
  });

  test('should submit form when Create Podcast is clicked', async ({ page }) => {
    // Mock successful API response
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          podcastId: 123,
          title: 'My Amazing Podcast',
          status: 'active',
        }),
      });
    });

    // Click Create Podcast
    await page.getByTestId('create-podcast-button').click();

    // Should show success toast
    await expect(page.getByText(/podcast created successfully/i)).toBeVisible();

    // Should redirect to podcasts list
    await expect(page).toHaveURL('/podcasts');
  });

  test('should handle submission error gracefully', async ({ page }) => {
    // Mock error API response
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      await route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({
          error: 'Title already exists',
        }),
      });
    });

    // Click Create Podcast
    await page.getByTestId('create-podcast-button').click();

    // Should show error toast
    await expect(page.getByText(/title already exists/i)).toBeVisible();

    // Should stay on review page
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();

    // Button should be re-enabled
    await expect(page.getByTestId('create-podcast-button')).toBeEnabled();
  });

  test('should save as draft when Save as Draft is clicked', async ({ page }) => {
    // Mock successful API response
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          podcastId: 123,
          title: 'My Amazing Podcast',
          status: 'draft',
        }),
      });
    });

    // Click Save as Draft
    await page.getByTestId('save-draft-button').click();

    // Should show success toast
    await expect(page.getByText(/podcast saved as draft/i)).toBeVisible();

    // Should redirect to podcasts list
    await expect(page).toHaveURL('/podcasts');
  });

  test('should navigate back to Step 4 when Back is clicked', async ({ page }) => {
    // Click Back
    await page.getByTestId('wizard-back-button').click();

    // Should navigate to Step 4
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    await expect(page.getByTestId('wizard-step-5')).not.toBeVisible();
  });

  test('should display cover image preview if uploaded', async ({ page }) => {
    // Navigate back to Step 1
    await page.getByTestId('wizard-back-button').click();
    await page.getByTestId('wizard-back-button').click();
    await page.getByTestId('wizard-back-button').click();
    await page.getByTestId('wizard-back-button').click();

    // Upload image
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: 'cover.jpg',
      mimeType: 'image/jpeg',
      buffer: Buffer.from('fake-image'),
    });

    // Navigate back to review
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('wizard-next-button').click();

    // Should show cover image in review
    const section = page.getByTestId('review-section-basic-info');
    await expect(section.getByTestId('review-cover-image')).toBeVisible();
  });

  test('should upload cover image before creating podcast', async ({ page }) => {
    // Mock cover upload endpoint
    await page.route('**/api/v1/f004/podcasts/upload-cover', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          url: 'https://example.com/covers/abc123.jpg',
        }),
      });
    });

    // Mock podcast creation endpoint
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      const request = route.request();
      const body = JSON.parse(request.postData() || '{}');

      // Should include cover image URL
      expect(body.coverImageUrl).toBe('https://example.com/covers/abc123.jpg');

      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({ podcastId: 123 }),
      });
    });

    // Add cover image (navigate back to Step 1)
    await page.getByTestId('wizard-back-button').click();
    await page.getByTestId('wizard-back-button').click();
    await page.getByTestId('wizard-back-button').click();
    await page.getByTestId('wizard-back-button').click();

    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: 'cover.jpg',
      mimeType: 'image/jpeg',
      buffer: Buffer.from('fake-image'),
    });

    // Navigate back to review
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('wizard-next-button').click();

    // Submit
    await page.getByTestId('create-podcast-button').click();

    // Both endpoints should have been called
    // (verified by mock expectations)
  });
});
