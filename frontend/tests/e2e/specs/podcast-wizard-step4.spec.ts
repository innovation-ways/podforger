/**
 * E2E tests for Podcast Wizard - Step 4: Content Areas Selection
 * Tests content area selection with 1-3 selection limit
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 4: Content Areas Selection', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step4-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // Fill Step 1
    await page.getByTestId('title-input').fill('Test Podcast');
    await page.getByTestId('description-input').fill('Test podcast description');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 2
    await page.getByTestId('target-duration-input').fill('20');
    await page.getByTestId('frequency-daily').check();
    await page.getByTestId('time-of-day-input').fill('09:00');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 3
    await page.getByTestId('host-radio-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 4
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
  });

  test('should display content areas selection section', async ({ page }) => {
    await expect(page.getByText('Select Content Areas')).toBeVisible();
    await expect(page.getByText(/select 1-3 content areas/i)).toBeVisible();
  });

  test('should display all 6 content area cards', async ({ page }) => {
    // Should show all 6 content areas from mock data
    await expect(page.getByTestId('content-area-card-1')).toBeVisible(); // Tech & AI
    await expect(page.getByTestId('content-area-card-2')).toBeVisible(); // Finance
    await expect(page.getByTestId('content-area-card-3')).toBeVisible(); // Gardening
    await expect(page.getByTestId('content-area-card-4')).toBeVisible(); // Home Renovations
    await expect(page.getByTestId('content-area-card-5')).toBeVisible(); // Health & Fitness
    await expect(page.getByTestId('content-area-card-6')).toBeVisible(); // Business
  });

  test('should display content area card details', async ({ page }) => {
    const card1 = page.getByTestId('content-area-card-1');

    // Should show name
    await expect(card1.getByText('Tech & AI')).toBeVisible();

    // Should show description
    await expect(card1.getByText(/technology news.*artificial intelligence/i)).toBeVisible();

    // Should show icon (if implemented)
    // await expect(card1.locator('[data-icon="cpu"]')).toBeVisible();
  });

  test('should validate minimum 1 content area required', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // No selection initially - Next should be disabled
    await expect(nextButton).toBeDisabled();

    // Error may not show until user interaction - check if element exists
    const errorElement = page.getByTestId('content-areas-error');
    const errorCount = await errorElement.count();
    if (errorCount > 0) {
      await expect(errorElement).toBeVisible();
    }
  });

  test('should allow selecting content areas via checkboxes', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select first content area
    await page.getByTestId('content-area-checkbox-1').check();

    // Checkbox should be checked
    await expect(page.getByTestId('content-area-checkbox-1')).toBeChecked();

    // Error should not be visible (if it was shown)
    await expect(page.getByTestId('content-areas-error')).not.toBeVisible();

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();

    // Selection counter should show "Selected: 1/3"
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 1/3');
  });

  test('should allow selecting up to 3 content areas', async ({ page }) => {
    // Select 3 content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();

    // All should be selected
    await expect(page.getByTestId('content-area-checkbox-1')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-2')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-3')).toBeChecked();

    // Counter should show "Selected: 3/3"
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 3/3');
  });

  test('should enforce maximum 3 content areas', async ({ page }) => {
    // Select 3 content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();

    // 4th checkbox should be disabled
    await expect(page.getByTestId('content-area-checkbox-4')).toBeDisabled();

    // Counter should show "Selected: 3/3" (max reached)
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 3/3');
  });

  test('should re-enable checkboxes when deselecting from max 3', async ({ page }) => {
    // Select 3 content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();

    // 4th should be disabled
    await expect(page.getByTestId('content-area-checkbox-4')).toBeDisabled();

    // Uncheck one
    await page.getByTestId('content-area-checkbox-1').uncheck();

    // 4th should now be enabled
    await expect(page.getByTestId('content-area-checkbox-4')).toBeEnabled();

    // Counter should show "Selected: 2/3"
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 2/3');
  });

  test('should show selection counter (X/3)', async ({ page }) => {
    // Initially 0
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 0/3');

    // Select 1
    await page.getByTestId('content-area-checkbox-1').check();
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 1/3');

    // Select 2 more
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 3/3');

    // Uncheck 1
    await page.getByTestId('content-area-checkbox-2').uncheck();
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 2/3');
  });

  test('should enable Next button when at least 1 area selected', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select 1 area
    await page.getByTestId('content-area-checkbox-1').check();
    await expect(nextButton).toBeEnabled();

    // Select more - still enabled
    await page.getByTestId('content-area-checkbox-2').check();
    await expect(nextButton).toBeEnabled();

    // Uncheck all - disabled again
    await page.getByTestId('content-area-checkbox-1').uncheck();
    await page.getByTestId('content-area-checkbox-2').uncheck();
    await expect(nextButton).toBeDisabled();
  });

  test('should navigate to Step 5 when Next is clicked with valid selection', async ({ page }) => {
    // Select content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-3').check();

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 5 (Review)
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();
    await expect(page.getByTestId('wizard-step-4')).not.toBeVisible();
  });

  test('should navigate back to Step 3 when Back is clicked', async ({ page }) => {
    // Click Back
    await page.getByTestId('wizard-back-button').click();

    // Should navigate to step 3
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-step-4')).not.toBeVisible();
  });

  test('should persist content area selections when navigating back and forth', async ({ page }) => {
    // Select areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-3').check();
    await page.getByTestId('content-area-checkbox-5').check();

    // Navigate to Step 5
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();

    // Navigate back to Step 4
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();

    // Selections should be preserved
    await expect(page.getByTestId('content-area-checkbox-1')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-3')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-5')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-2')).not.toBeChecked();
  });

  test('should have accessible ARIA labels for screen readers', async ({ page }) => {
    const checkbox1 = page.getByTestId('content-area-checkbox-1');

    // Should have proper ARIA attributes
    await expect(checkbox1).toHaveAttribute('type', 'checkbox');
    await expect(checkbox1).toHaveAttribute('aria-label', /tech.*ai/i);
  });

  test('should display content areas in a responsive grid', async ({ page }) => {
    const grid = page.locator('[data-testid="content-areas-grid"]');

    // Grid should exist
    await expect(grid).toBeVisible();

    // Should have grid layout class
    await expect(grid).toHaveClass(/grid/);
  });
});
