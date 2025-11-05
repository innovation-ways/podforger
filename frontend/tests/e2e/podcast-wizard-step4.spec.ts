/**
 * E2E tests for Podcast Wizard - Step 4: Content Areas Selection
 * Tests content area selection with 1-5 selection limit
 */

import { test, expect } from '@playwright/test';

test.describe('Podcast Wizard - Step 4: Content Areas Selection', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');

    // Fill Step 1
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('Test podcast description');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 2
    await page.getByLabel('Target Duration').fill('20');
    await page.getByLabel('Daily').check();
    await page.getByLabel('Time of Day').fill('09:00');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 3
    await page.getByTestId('host-radio-1').check();
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 4
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
  });

  test('should display content areas selection section', async ({ page }) => {
    await expect(page.getByText('Select Content Areas')).toBeVisible();
    await expect(page.getByText(/select 1-5 content areas/i)).toBeVisible();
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

    // Should show error
    await expect(page.getByText(/please select at least one content area/i)).toBeVisible();
  });

  test('should allow selecting content areas via checkboxes', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select first content area
    await page.getByTestId('content-area-checkbox-1').check();

    // Card should show selected state
    await expect(page.getByTestId('content-area-card-1')).toHaveClass(/selected|checked/);

    // Error should disappear
    await expect(page.getByText(/please select at least one content area/i)).not.toBeVisible();

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();

    // Selection counter should show 1/5
    await expect(page.getByText(/selected.*1.*5/i)).toBeVisible();
  });

  test('should allow selecting up to 5 content areas', async ({ page }) => {
    // Select 5 content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();
    await page.getByTestId('content-area-checkbox-4').check();
    await page.getByTestId('content-area-checkbox-5').check();

    // All should be selected
    await expect(page.getByTestId('content-area-checkbox-1')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-2')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-3')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-4')).toBeChecked();
    await expect(page.getByTestId('content-area-checkbox-5')).toBeChecked();

    // Counter should show 5/5
    await expect(page.getByText(/selected.*5.*5/i)).toBeVisible();
  });

  test('should enforce maximum 5 content areas', async ({ page }) => {
    // Select 5 content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();
    await page.getByTestId('content-area-checkbox-4').check();
    await page.getByTestId('content-area-checkbox-5').check();

    // 6th checkbox should be disabled
    await expect(page.getByTestId('content-area-checkbox-6')).toBeDisabled();

    // Should show max reached message
    await expect(page.getByText(/maximum 5 content areas/i)).toBeVisible();
  });

  test('should re-enable checkboxes when deselecting from max 5', async ({ page }) => {
    // Select 5 content areas
    await page.getByTestId('content-area-checkbox-1').check();
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();
    await page.getByTestId('content-area-checkbox-4').check();
    await page.getByTestId('content-area-checkbox-5').check();

    // 6th should be disabled
    await expect(page.getByTestId('content-area-checkbox-6')).toBeDisabled();

    // Uncheck one
    await page.getByTestId('content-area-checkbox-1').uncheck();

    // 6th should now be enabled
    await expect(page.getByTestId('content-area-checkbox-6')).toBeEnabled();

    // Counter should show 4/5
    await expect(page.getByText(/selected.*4.*5/i)).toBeVisible();
  });

  test('should show selection counter (X/5)', async ({ page }) => {
    // Initially 0
    await expect(page.getByText(/selected.*0.*5/i)).toBeVisible();

    // Select 1
    await page.getByTestId('content-area-checkbox-1').check();
    await expect(page.getByText(/selected.*1.*5/i)).toBeVisible();

    // Select 2 more
    await page.getByTestId('content-area-checkbox-2').check();
    await page.getByTestId('content-area-checkbox-3').check();
    await expect(page.getByText(/selected.*3.*5/i)).toBeVisible();

    // Uncheck 1
    await page.getByTestId('content-area-checkbox-2').uncheck();
    await expect(page.getByText(/selected.*2.*5/i)).toBeVisible();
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
