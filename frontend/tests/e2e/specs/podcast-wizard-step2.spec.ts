/**
 * E2E tests for Podcast Wizard - Step 2: Episode Configuration
 * Tests duration, segments, frequency, and schedule settings
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 2: Episode Configuration', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step2-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // Fill Step 1 with valid data
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('Test podcast description for step 2 testing');

    // Navigate to Step 2
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
  });

  test('should display episode configuration form fields', async ({ page }) => {
    // Target duration slider
    await expect(page.getByLabel('Target Duration')).toBeVisible();

    // Segment mix checkboxes
    await expect(page.getByLabel('Include Intro')).toBeVisible();
    await expect(page.getByLabel('Include News')).toBeVisible();
    await expect(page.getByLabel('Include Topics')).toBeVisible();
    await expect(page.getByLabel('Include Outro')).toBeVisible();

    // Episode frequency radio buttons
    await expect(page.getByLabel('Daily')).toBeVisible();
    await expect(page.getByLabel('Weekly')).toBeVisible();
    await expect(page.getByLabel('Manual')).toBeVisible();
  });

  test('should validate target duration (10-60 minutes)', async ({ page }) => {
    const durationSlider = page.getByLabel('Target Duration');

    // Should default to 20 minutes
    await expect(durationSlider).toHaveValue('20');

    // Should allow setting to 10 minutes (minimum)
    await durationSlider.fill('10');
    await expect(durationSlider).toHaveValue('10');

    // Should allow setting to 60 minutes (maximum)
    await durationSlider.fill('60');
    await expect(durationSlider).toHaveValue('60');

    // Should display current value
    await expect(page.getByText('60 minutes')).toBeVisible();
  });

  test('should validate segment mix (at least one segment required)', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // All segments should be checked by default
    await expect(page.getByLabel('Include Intro')).toBeChecked();
    await expect(page.getByLabel('Include News')).toBeChecked();
    await expect(page.getByLabel('Include Topics')).toBeChecked();
    await expect(page.getByLabel('Include Outro')).toBeChecked();

    // Uncheck all segments
    await page.getByLabel('Include Intro').uncheck();
    await page.getByLabel('Include News').uncheck();
    await page.getByLabel('Include Topics').uncheck();
    await page.getByLabel('Include Outro').uncheck();

    // Should show error
    await expect(page.getByText(/at least one segment must be selected/i)).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Check one segment - error should disappear
    await page.getByLabel('Include Topics').check();
    await expect(page.getByText(/at least one segment must be selected/i)).not.toBeVisible();
    await expect(nextButton).toBeEnabled();
  });

  test('should show/hide schedule fields based on frequency selection', async ({ page }) => {
    // Select Manual - no schedule fields should show
    await page.getByLabel('Manual').check();
    await expect(page.getByLabel('Day of Week')).not.toBeVisible();
    await expect(page.getByLabel('Time of Day')).not.toBeVisible();

    // Select Daily - should show time of day only
    await page.getByLabel('Daily').check();
    await expect(page.getByLabel('Time of Day')).toBeVisible();
    await expect(page.getByLabel('Day of Week')).not.toBeVisible();

    // Select Weekly - should show both day and time
    await page.getByLabel('Weekly').check();
    await expect(page.getByLabel('Day of Week')).toBeVisible();
    await expect(page.getByLabel('Time of Day')).toBeVisible();
  });

  test('should validate weekly frequency requires day of week', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select Weekly frequency
    await page.getByLabel('Weekly').check();

    // Day of week should be required
    await expect(page.getByLabel('Day of Week')).toBeVisible();

    // Try to proceed without selecting day - should show error
    await nextButton.click();
    await expect(page.getByText(/day of week is required/i)).toBeVisible();

    // Select a day
    await page.getByLabel('Day of Week').selectOption('1'); // Monday

    // Error should disappear
    await expect(page.getByText(/day of week is required/i)).not.toBeVisible();
  });

  test('should validate daily/weekly frequency requires time of day', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select Daily frequency
    await page.getByLabel('Daily').check();

    // Time of day should be visible
    await expect(page.getByLabel('Time of Day')).toBeVisible();

    // Should have default time
    const timeInput = page.getByLabel('Time of Day');
    await expect(timeInput).toHaveValue(/\d{2}:\d{2}/);

    // Clear time and try to proceed
    await timeInput.fill('');
    await nextButton.click();
    await expect(page.getByText(/publication time is required/i)).toBeVisible();

    // Set valid time
    await timeInput.fill('09:00');
    await expect(page.getByText(/publication time is required/i)).not.toBeVisible();
  });

  test('should allow selecting day of week for weekly frequency', async ({ page }) => {
    // Select Weekly
    await page.getByLabel('Weekly').check();

    const daySelect = page.getByLabel('Day of Week');

    // Should have all days available
    await daySelect.click();
    await expect(page.getByRole('option', { name: 'Sunday' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Monday' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Tuesday' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Wednesday' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Thursday' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Friday' })).toBeVisible();
    await expect(page.getByRole('option', { name: 'Saturday' })).toBeVisible();

    // Select Saturday
    await page.getByRole('option', { name: 'Saturday' }).click();
    await expect(daySelect).toHaveValue('6');
  });

  test('should enable Next button when all fields are valid', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Set duration
    await page.getByLabel('Target Duration').fill('30');

    // Keep default segments (all checked)

    // Select frequency
    await page.getByLabel('Daily').check();

    // Set time
    await page.getByLabel('Time of Day').fill('09:00');

    // Next should be enabled
    await expect(nextButton).toBeEnabled();
  });

  test('should navigate to Step 3 when Next is clicked with valid data', async ({ page }) => {
    // Fill valid data
    await page.getByLabel('Target Duration').fill('25');
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Day of Week').selectOption('1'); // Monday
    await page.getByLabel('Time of Day').fill('08:00');

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 3
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-step-2')).not.toBeVisible();
  });

  test('should navigate back to Step 1 when Back is clicked', async ({ page }) => {
    // Click Back
    await page.getByTestId('wizard-back-button').click();

    // Should navigate to step 1
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await expect(page.getByTestId('wizard-step-2')).not.toBeVisible();
  });

  test('should persist form data when navigating back and forth', async ({ page }) => {
    // Fill Step 2 data
    await page.getByLabel('Target Duration').fill('45');
    await page.getByLabel('Include Intro').uncheck();
    await page.getByLabel('Include News').check();
    await page.getByLabel('Include Topics').check();
    await page.getByLabel('Include Outro').uncheck();
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Day of Week').selectOption('5'); // Friday
    await page.getByLabel('Time of Day').fill('16:00');

    // Navigate to Step 3
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();

    // Navigate back to Step 2
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();

    // Data should be preserved
    await expect(page.getByLabel('Target Duration')).toHaveValue('45');
    await expect(page.getByLabel('Include Intro')).not.toBeChecked();
    await expect(page.getByLabel('Include News')).toBeChecked();
    await expect(page.getByLabel('Include Topics')).toBeChecked();
    await expect(page.getByLabel('Include Outro')).not.toBeChecked();
    await expect(page.getByLabel('Weekly')).toBeChecked();
    await expect(page.getByLabel('Day of Week')).toHaveValue('5');
    await expect(page.getByLabel('Time of Day')).toHaveValue('16:00');
  });

  test('should display duration value dynamically as slider moves', async ({ page }) => {
    const slider = page.getByLabel('Target Duration');

    // Set to 15 minutes
    await slider.fill('15');
    await expect(page.getByText('15 minutes')).toBeVisible();

    // Set to 45 minutes
    await slider.fill('45');
    await expect(page.getByText('45 minutes')).toBeVisible();
  });
});
