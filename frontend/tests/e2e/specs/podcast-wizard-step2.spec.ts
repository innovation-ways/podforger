/**
 * E2E tests for Podcast Wizard - Step 3: Episode Configuration
 * Tests duration, segments, frequency, and schedule settings
 *
 * F108: Wizard step order changed - Episode Config is now Step 3
 * New order: 1) Content Areas, 2) Basic Info, 3) Episode Config, 4) Casters, 5) Review
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 3: Episode Configuration', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step3-episodeconfig-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    // Wait for wizard to be ready instead of networkidle (more reliable, avoids timeout on persistent connections)
    await expect(page.getByTestId('wizard-step-1')).toBeVisible({ timeout: 15000 });

    // F108: Step 1 - Content Areas - select one content area
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // F108: Step 2 - Basic Info - fill with valid data
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('Test podcast description for step 3 testing');
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 3 (Episode Config)
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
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

  test('should show day of week selector for weekly frequency', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select Weekly frequency
    await page.getByTestId('frequency-weekly').check();

    // Day of week selector should be visible
    await expect(page.getByTestId('day-of-week-select')).toBeVisible();

    // Weekly frequency initializes with default day (Monday = 1)
    await expect(page.getByTestId('day-of-week-select')).toHaveValue('1');

    // Next button should be enabled with valid default
    await expect(nextButton).toBeEnabled();

    // Can change to different day
    await page.getByTestId('day-of-week-select').selectOption('5'); // Friday
    await expect(page.getByTestId('day-of-week-select')).toHaveValue('5');
  });

  test('should show time of day input for daily/weekly frequency', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select Daily frequency
    await page.getByTestId('frequency-daily').check();

    // Time of day input should be visible
    const timeInput = page.getByTestId('time-of-day-input');
    await expect(timeInput).toBeVisible();

    // Should have default time (09:00)
    await expect(timeInput).toHaveValue('09:00');

    // Next button should be enabled with valid default
    await expect(nextButton).toBeEnabled();

    // Can change to different time
    await timeInput.fill('14:30');
    await expect(timeInput).toHaveValue('14:30');
  });

  test('should allow selecting day of week for weekly frequency', async ({ page }) => {
    // Select Weekly
    await page.getByTestId('frequency-weekly').check();

    const daySelect = page.getByTestId('day-of-week-select');

    // Should have all days available (native select - verify by selecting)
    await expect(daySelect).toBeVisible();

    // Select Saturday (value 6)
    await daySelect.selectOption('6');
    await expect(daySelect).toHaveValue('6');

    // Verify Monday works too
    await daySelect.selectOption('1');
    await expect(daySelect).toHaveValue('1');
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

  test('should navigate to Step 4 when Next is clicked with valid data', async ({ page }) => {
    // Fill valid data
    await page.getByLabel('Target Duration').fill('25');
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Day of Week').selectOption('1'); // Monday
    await page.getByLabel('Time of Day').fill('08:00');

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 4 (Casters - F108)
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    await expect(page.getByTestId('wizard-step-3')).not.toBeVisible();
  });

  test('should navigate back to Step 2 when Back is clicked', async ({ page }) => {
    // Click Back
    await page.getByTestId('wizard-back-button').click();

    // Should navigate to step 2 (Basic Info - F108)
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-step-3')).not.toBeVisible();
  });

  test('should persist form data when navigating back and forth', async ({ page }) => {
    // Fill Step 3 (Episode Config) data
    await page.getByLabel('Target Duration').fill('45');
    await page.getByLabel('Include Intro').uncheck();
    await page.getByLabel('Include News').check();
    await page.getByLabel('Include Topics').check();
    await page.getByLabel('Include Outro').uncheck();
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Day of Week').selectOption('5'); // Friday
    await page.getByLabel('Time of Day').fill('16:00');

    // Navigate to Step 4 (Casters - F108)
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();

    // Navigate back to Step 3 (Episode Config)
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();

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
    const durationInput = page.getByTestId('target-duration-input');

    // Set to 15 minutes
    await durationInput.fill('15');
    await expect(durationInput).toHaveValue('15');

    // Set to 45 minutes
    await durationInput.fill('45');
    await expect(durationInput).toHaveValue('45');
  });
});
