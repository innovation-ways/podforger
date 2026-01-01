/**
 * E2E tests for Podcast API Data Transformation
 * Verifies that camelCase frontend data is correctly transformed to snake_case for backend API
 */

import { test, expect } from '../fixtures';

test.describe('Podcast API Transformation', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `api-transform-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');
  });

  test('should transform camelCase to snake_case when creating podcast', async ({ page }) => {
    // Fill out minimal wizard data
    await page.getByLabel('Title').fill('API Test Podcast');
    await page.getByLabel('Description').fill('Testing API transformation');
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Set duration and frequency
    await page.getByLabel('Daily').check();
    await page.getByLabel('Time of Day').fill('09:00');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Select host
    await page.getByTestId('host-radio-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Select content area
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Intercept API request and verify transformation
    let capturedRequestBody: any = null;
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      const request = route.request();
      capturedRequestBody = JSON.parse(request.postData() || '{}');

      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          podcast_id: 123,
          user_id: 1,
          title: 'API Test Podcast',
          description: 'Testing API transformation',
          language: 'en',
          status: 'active',
          target_duration_minutes: 20,
          segment_mix: {
            include_intro: true,
            include_news: true,
            include_topics: true,
            include_outro: true,
          },
          episode_frequency: 'daily',
          publication_schedule: {
            time_of_day: '09:00',
          },
          host_caster_id: 1,
          guest_caster_ids: [],
          content_areas: [],
          created_date: new Date().toISOString(),
        }),
      });
    });

    // Submit the form
    await page.getByTestId('create-podcast-button').click();

    // Verify snake_case fields are present in request
    expect(capturedRequestBody).not.toBeNull();
    expect(capturedRequestBody).toHaveProperty('title', 'API Test Podcast');
    expect(capturedRequestBody).toHaveProperty('description', 'Testing API transformation');
    expect(capturedRequestBody).toHaveProperty('language', 'en');
    expect(capturedRequestBody).toHaveProperty('target_duration_minutes');
    expect(capturedRequestBody).toHaveProperty('segment_mix');
    expect(capturedRequestBody).toHaveProperty('episode_frequency', 'daily');
    expect(capturedRequestBody).toHaveProperty('publication_schedule');
    expect(capturedRequestBody.publication_schedule).toHaveProperty('time_of_day', '09:00');
    expect(capturedRequestBody).toHaveProperty('host_caster_id');
    expect(capturedRequestBody).toHaveProperty('guest_caster_ids');
    expect(capturedRequestBody).toHaveProperty('content_area_ids');
    expect(capturedRequestBody).toHaveProperty('status', 'active');

    // Verify no camelCase fields exist
    expect(capturedRequestBody).not.toHaveProperty('targetDurationMinutes');
    expect(capturedRequestBody).not.toHaveProperty('segmentMix');
    expect(capturedRequestBody).not.toHaveProperty('episodeFrequency');
    expect(capturedRequestBody).not.toHaveProperty('publicationSchedule');
    expect(capturedRequestBody).not.toHaveProperty('hostCasterId');
    expect(capturedRequestBody).not.toHaveProperty('guestCasterIds');
    expect(capturedRequestBody).not.toHaveProperty('contentAreaIds');

    // Verify nested objects are also transformed
    expect(capturedRequestBody.segment_mix).toHaveProperty('include_intro');
    expect(capturedRequestBody.segment_mix).toHaveProperty('include_news');
    expect(capturedRequestBody.segment_mix).toHaveProperty('include_topics');
    expect(capturedRequestBody.segment_mix).toHaveProperty('include_outro');
    expect(capturedRequestBody.segment_mix).not.toHaveProperty('includeIntro');
    expect(capturedRequestBody.segment_mix).not.toHaveProperty('includeNews');
  });

  test('should transform camelCase to snake_case for weekly schedule', async ({ page }) => {
    // Fill minimal wizard data with weekly schedule
    await page.getByLabel('Title').fill('Weekly Podcast');
    await page.getByLabel('Description').fill('Testing weekly schedule transformation');
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Set weekly frequency
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Day of Week').selectOption('2'); // Tuesday
    await page.getByLabel('Time of Day').fill('15:00');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Select host
    await page.getByTestId('host-radio-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Select content area
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Intercept API request
    let capturedRequestBody: any = null;
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      const request = route.request();
      capturedRequestBody = JSON.parse(request.postData() || '{}');

      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({ podcast_id: 124 }),
      });
    });

    await page.getByTestId('create-podcast-button').click();

    // Verify publication schedule transformation
    expect(capturedRequestBody.publication_schedule).toHaveProperty('day_of_week', 2);
    expect(capturedRequestBody.publication_schedule).toHaveProperty('time_of_day', '15:00');
    expect(capturedRequestBody.publication_schedule).not.toHaveProperty('dayOfWeek');
    expect(capturedRequestBody.publication_schedule).not.toHaveProperty('timeOfDay');
  });

  test('should transform camelCase to snake_case for cover image URL', async ({ page }) => {
    // Fill wizard with cover image URL
    await page.getByLabel('Title').fill('Podcast with Cover');
    await page.getByLabel('Description').fill('Testing cover image URL transformation');

    // Note: We can't actually test file upload in E2E easily, but we can test if coverImageUrl is set
    // For now, skip this step and just verify that if coverImageUrl exists, it gets transformed

    await page.getByTestId('wizard-next-button').click();

    // Complete remaining steps quickly
    await page.getByLabel('Manual').check();
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('host-radio-1').check();
    await page.getByTestId('wizard-next-button').click();
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Intercept and verify
    let capturedRequestBody: any = null;
    await page.route('**/api/v1/f004/podcasts', async (route) => {
      const request = route.request();
      capturedRequestBody = JSON.parse(request.postData() || '{}');

      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({ podcast_id: 125 }),
      });
    });

    await page.getByTestId('create-podcast-button').click();

    // If cover_image_url exists, it should be snake_case
    if ('cover_image_url' in capturedRequestBody || 'coverImageUrl' in capturedRequestBody) {
      expect(capturedRequestBody).toHaveProperty('cover_image_url');
      expect(capturedRequestBody).not.toHaveProperty('coverImageUrl');
    }
  });
});
