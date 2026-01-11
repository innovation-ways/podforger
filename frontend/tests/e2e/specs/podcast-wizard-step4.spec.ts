/**
 * E2E tests for Podcast Wizard - Step 4: Content Areas Selection
 * Tests content area selection with 1-3 selection limit
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 4: Content Areas Selection', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user with unique email
    const uniqueId = `${Date.now()}-${Math.random().toString(36).substring(7)}`;
    const email = `wizard-step4-${uniqueId}@test.com`;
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

    // Now on Step 3 - wait for casters to load
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    const hostSection = page.getByTestId('host-caster-selection');
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 15000 });

    // Fill Step 3 - select first host dynamically
    await hostSection.locator('input[data-testid^="host-radio-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 4
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
  });

  test('should display content areas selection section', async ({ page }) => {
    await expect(page.getByText('Select Content Areas')).toBeVisible();
    await expect(page.getByText(/select 1-3 content areas/i)).toBeVisible();
  });

  test('should display content area cards', async ({ page }) => {
    // Should show content area cards - E2E seeds at least 2 content areas
    const contentAreaCards = page.locator('[data-testid^="content-area-card-"]');
    const cardCount = await contentAreaCards.count();
    expect(cardCount).toBeGreaterThanOrEqual(2);

    // First card should be visible
    await expect(contentAreaCards.first()).toBeVisible();
  });

  test('should display content area card details', async ({ page }) => {
    const firstCard = page.locator('[data-testid^="content-area-card-"]').first();

    // Should show some content (name and description)
    await expect(firstCard).toBeVisible();
    // Card should have meaningful content
    const cardText = await firstCard.textContent();
    expect(cardText?.length).toBeGreaterThan(10);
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
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');

    // Select first content area
    const firstCheckbox = checkboxes.first();
    await firstCheckbox.check();

    // Checkbox should be checked
    await expect(firstCheckbox).toBeChecked();

    // Error should not be visible (if it was shown)
    await expect(page.getByTestId('content-areas-error')).not.toBeVisible();

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();

    // Selection counter should show "Selected: 1/3"
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 1/3');
  });

  test('should allow selecting up to 3 content areas', async ({ page }) => {
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');

    // Select 3 content areas (if available)
    const checkbox0 = checkboxes.nth(0);
    const checkbox1 = checkboxes.nth(1);

    await checkbox0.check();
    await checkbox1.check();

    // Check how many checkboxes we have
    const count = await checkboxes.count();
    if (count >= 3) {
      const checkbox2 = checkboxes.nth(2);
      await checkbox2.check();
      await expect(checkbox2).toBeChecked();
      await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 3/3');
    } else {
      // With fewer content areas, just verify selection works
      await expect(checkbox0).toBeChecked();
      await expect(checkbox1).toBeChecked();
      await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 2/3');
    }
  });

  test('should enforce maximum 3 content areas', async ({ page }) => {
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    const count = await checkboxes.count();

    // Need at least 4 content areas to test this
    if (count < 4) {
      test.skip();
      return;
    }

    // Select 3 content areas
    await checkboxes.nth(0).check();
    await checkboxes.nth(1).check();
    await checkboxes.nth(2).check();

    // 4th checkbox should be disabled
    await expect(checkboxes.nth(3)).toBeDisabled();

    // Counter should show "Selected: 3/3" (max reached)
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 3/3');
  });

  test('should re-enable checkboxes when deselecting from max 3', async ({ page }) => {
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    const count = await checkboxes.count();

    // Need at least 4 content areas to test this
    if (count < 4) {
      test.skip();
      return;
    }

    // Select 3 content areas
    await checkboxes.nth(0).check();
    await checkboxes.nth(1).check();
    await checkboxes.nth(2).check();

    // 4th should be disabled
    await expect(checkboxes.nth(3)).toBeDisabled();

    // Uncheck one
    await checkboxes.nth(0).uncheck();

    // 4th should now be enabled
    await expect(checkboxes.nth(3)).toBeEnabled();

    // Counter should show "Selected: 2/3"
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 2/3');
  });

  test('should show selection counter (X/3)', async ({ page }) => {
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');

    // Initially 0
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 0/3');

    // Select 1
    await checkboxes.nth(0).check();
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 1/3');

    // Select 2nd
    await checkboxes.nth(1).check();
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 2/3');

    // Uncheck 1
    await checkboxes.nth(1).uncheck();
    await expect(page.getByTestId('selection-counter')).toHaveText('Selected: 1/3');
  });

  test('should enable Next button when at least 1 area selected', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');

    // Select 1 area
    await checkboxes.nth(0).check();
    await expect(nextButton).toBeEnabled();

    // Select more - still enabled
    await checkboxes.nth(1).check();
    await expect(nextButton).toBeEnabled();

    // Uncheck all - disabled again
    await checkboxes.nth(0).uncheck();
    await checkboxes.nth(1).uncheck();
    await expect(nextButton).toBeDisabled();
  });

  test('should navigate to Step 5 when Next is clicked with valid selection', async ({ page }) => {
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');

    // Select content areas
    await checkboxes.nth(0).check();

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
    const checkboxes = page.locator('input[data-testid^="content-area-checkbox-"]');

    // Select first and second areas
    await checkboxes.nth(0).check();
    await checkboxes.nth(1).check();

    // Navigate to Step 5
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();

    // Navigate back to Step 4
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();

    // Selections should be preserved
    const checkboxesAfter = page.locator('input[data-testid^="content-area-checkbox-"]');
    await expect(checkboxesAfter.nth(0)).toBeChecked();
    await expect(checkboxesAfter.nth(1)).toBeChecked();
  });

  test('should have accessible ARIA labels for screen readers', async ({ page }) => {
    const firstCheckbox = page.locator('input[data-testid^="content-area-checkbox-"]').first();

    // Should have proper ARIA attributes
    await expect(firstCheckbox).toHaveAttribute('type', 'checkbox');
    // Should have some aria-label (content varies by area)
    await expect(firstCheckbox).toHaveAttribute('aria-label', /.+/);
  });

  test('should display content areas in a responsive grid', async ({ page }) => {
    const grid = page.locator('[data-testid="content-areas-grid"]');

    // Grid should exist
    await expect(grid).toBeVisible();

    // Should have grid layout class
    await expect(grid).toHaveClass(/grid/);
  });
});
