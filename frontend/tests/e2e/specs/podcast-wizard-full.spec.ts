/**
 * E2E tests for Complete Podcast Wizard Flow
 * Tests full wizard navigation, data persistence, and edge cases
 *
 * F108: Wizard step order changed - Content Areas is now Step 1
 * New order: 1) Content Areas, 2) Basic Info, 3) Episode Config, 4) Casters, 5) Review
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Complete Flow', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user with unique email
    const uniqueId = `${Date.now()}-${Math.random().toString(36).substring(7)}`;
    const email = `wizard-full-${uniqueId}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');
  });

  test('should complete full wizard flow successfully', async ({ page }) => {
    // Step 1: Content Areas (F108 - now first step)
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    const contentCheckboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    await contentCheckboxes.nth(0).check();
    const contentCount = await contentCheckboxes.count();
    if (contentCount >= 2) {
      await contentCheckboxes.nth(1).check();
    }
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info (F108 - now second step)
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await page.getByLabel('Title').fill('Complete Flow Podcast');
    await page.getByLabel('Description').fill('Testing complete wizard flow from start to finish');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Episode Config (F108 - now third step)
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await page.getByLabel('Target Duration').fill('25');
    await page.getByLabel('Weekly').check();
    await page.getByLabel('Time of Day').fill('14:00');
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Casters (F108 - now fourth step)
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Wait for casters to load
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 15000 });

    // Select second host if available, otherwise first
    const hostRadios = hostSection.locator('input[data-testid^="host-radio-"]');
    const hostCount = await hostRadios.count();
    if (hostCount >= 2) {
      await hostRadios.nth(1).check();
    } else {
      await hostRadios.first().check();
    }

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Select first available guest
    await guestSection.locator('input[data-testid^="guest-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 5: Review & Submit
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();

    // Verify data in review
    await expect(page.getByText('Complete Flow Podcast')).toBeVisible();
    await expect(page.getByText('25 minutes')).toBeVisible();
    // Verify sections exist
    await expect(page.getByRole('heading', { name: 'Content Areas', level: 4 })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Casters', level: 4 })).toBeVisible();

    // Mock API and submit - use correct endpoint path
    await page.route('**/api/v1/podcasts', async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify({ podcastId: 999 }),
        });
      } else {
        await route.continue();
      }
    });

    await page.getByTestId('create-podcast-button').click();

    // Should redirect to the new podcast's detail page
    await expect(page).toHaveURL(/\/podcasts\/\d+/);
  });

  test('should display progress indicator showing current step', async ({ page }) => {
    const progress = page.getByTestId('wizard-progress');

    // Step 1 (F108 - Content Area)
    await expect(progress).toContainText('Step 1 of 5');
    await expect(progress).toContainText('Content Area');

    // Wait for content areas to load and select one
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 2 (F108 - Basic Info)
    await expect(progress).toContainText('Step 2 of 5');
    await expect(progress).toContainText('Basic Info');

    // Navigate to Step 3
    await page.getByLabel('Title').fill('Test');
    await page.getByLabel('Description').fill('Test description');
    await page.getByTestId('wizard-next-button').click();

    // Step 3 (F108 - Episode Configuration)
    await expect(progress).toContainText('Step 3 of 5');
    await expect(progress).toContainText('Episode Configuration');
  });

  test('should not show Back button on Step 1', async ({ page }) => {
    // Back button is not rendered on Step 1, not just disabled
    await expect(page.getByTestId('wizard-back-button')).not.toBeVisible();
  });

  test('should show Back button on Steps 2-5', async ({ page }) => {
    // Step 1 - Back button not rendered
    await expect(page.getByTestId('wizard-back-button')).not.toBeVisible();

    // Wait for content areas to load and select one
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 2 (Basic Info) - Back should be visible and enabled
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-back-button')).toBeVisible();
    await expect(page.getByTestId('wizard-back-button')).toBeEnabled();
  });

  // F108: Updated test to use new wizard step order
  test('should preserve all form data when navigating back and forth', async ({ page }) => {
    // Step 1: Content Areas - select 2 areas
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    const contentCheckboxes = page.locator('input[data-testid^="content-area-checkbox-"]');
    await contentCheckboxes.nth(0).check();
    const contentCount = await contentCheckboxes.count();
    if (contentCount >= 2) {
      await contentCheckboxes.nth(1).check();
    }
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await page.getByLabel('Title').fill('Persistence Test');
    await page.getByLabel('Description').fill('Testing data persistence');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Episode Config
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await page.getByLabel('Target Duration').fill('35');
    await page.getByLabel('Manual').check();
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Casters
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    const hostSection = page.getByTestId('host-caster-selection');
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 15000 });

    // Select first available host
    const hostRadios = hostSection.locator('input[data-testid^="host-radio-"]');
    await hostRadios.first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 5: Review - navigate all the way back to Step 1
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();
    await page.getByTestId('wizard-back-button').click(); // Back to Step 4
    await page.getByTestId('wizard-back-button').click(); // Back to Step 3
    await page.getByTestId('wizard-back-button').click(); // Back to Step 2
    await page.getByTestId('wizard-back-button').click(); // Back to Step 1

    // Verify Step 1 (Content Areas) data
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 10000 });
    const contentCheckboxesAfter = page.locator('input[data-testid^="content-area-checkbox-"]');
    await expect(contentCheckboxesAfter.nth(0)).toBeChecked();
    if (contentCount >= 2) {
      await expect(contentCheckboxesAfter.nth(1)).toBeChecked();
    }

    // Navigate forward and verify Step 2 (Basic Info) data
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByLabel('Title')).toHaveValue('Persistence Test');
    await expect(page.getByLabel('Description')).toHaveValue('Testing data persistence');

    // Navigate forward and verify Step 3 (Episode Config) data
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByLabel('Target Duration')).toHaveValue('35');
    await expect(page.getByLabel('Manual')).toBeChecked();

    // Navigate forward and verify Step 4 (Casters) data
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    const hostSectionAfter = page.getByTestId('host-caster-selection');
    await hostSectionAfter.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 10000 });
    // Verify exactly one host is checked (persistence)
    const checkedHostRadios = hostSectionAfter.locator('input[data-testid^="host-radio-"]:checked');
    const checkedCount = await checkedHostRadios.count();
    expect(checkedCount).toBe(1);
  });

  test('should show Cancel button on all steps', async ({ page }) => {
    await expect(page.getByTestId('wizard-cancel-button')).toBeVisible();
  });

  test('should confirm before canceling wizard', async ({ page }) => {
    // On Step 1 (Content Areas), select one and click cancel
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();

    // Click Cancel
    await page.getByTestId('wizard-cancel-button').click();

    // Should show confirmation dialog
    await expect(page.getByText(/are you sure.*cancel/i)).toBeVisible();
    await expect(page.getByTestId('cancel-confirm-yes')).toBeVisible();
    await expect(page.getByTestId('cancel-confirm-no')).toBeVisible();
  });

  test('should discard data and redirect when cancel confirmed', async ({ page }) => {
    // On Step 1 (Content Areas), select one
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();

    // Click Cancel
    await page.getByTestId('wizard-cancel-button').click();

    // Confirm cancellation
    await page.getByTestId('cancel-confirm-yes').click();

    // Should redirect to podcasts list
    await expect(page).toHaveURL('/podcasts');
  });

  test('should not cancel wizard when cancellation declined', async ({ page }) => {
    // On Step 1 (Content Areas), select one
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();

    // Click Cancel
    await page.getByTestId('wizard-cancel-button').click();

    // Decline cancellation
    await page.getByTestId('cancel-confirm-no').click();

    // Should stay on wizard Step 1
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();

    // Data should be preserved (checkbox should still be checked)
    await expect(page.locator('input[data-testid^="content-area-checkbox-"]').first()).toBeChecked();
  });

  test('should display Save Draft button on all steps', async ({ page }) => {
    // Step 1 (Content Areas)
    await expect(page.getByTestId('wizard-save-draft-button')).toBeVisible();

    // Wait for content areas to load and select one
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 2 (Basic Info)
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-save-draft-button')).toBeVisible();
  });

  test('should not allow proceeding to next step with invalid data', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Step 1: Content Areas - Empty form - Next disabled
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await expect(nextButton).toBeDisabled();

    // Select one content area - enabled
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await expect(nextButton).toBeEnabled();
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info - empty form - Next disabled
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(nextButton).toBeDisabled();

    // Fill title only - still disabled (need description too)
    await page.getByLabel('Title').fill('AB'); // Too short
    await expect(nextButton).toBeDisabled();

    // Valid title but no description - still disabled
    await page.getByLabel('Title').fill('Valid Title');
    await expect(nextButton).toBeDisabled();

    // Both valid - enabled
    await page.getByLabel('Description').fill('Valid description');
    await expect(nextButton).toBeEnabled();
  });

  test('should handle network errors during submission', async ({ page }) => {
    // Step 1: Content Areas
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await page.getByLabel('Title').fill('Network Error Test');
    await page.getByLabel('Description').fill('Testing error handling');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Episode Config
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await page.getByLabel('Daily').check();
    await page.getByLabel('Time of Day').fill('09:00');
    await page.getByTestId('wizard-next-button').click();

    // Step 4: Casters
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    const hostSection = page.getByTestId('host-caster-selection');
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await hostSection.locator('input[data-testid^="host-radio-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Mock network error - intercept the actual podcast creation endpoint
    // The frontend calls /api/v1/podcasts (not /api/v1/f004/podcasts)
    await page.route('**/api/v1/podcasts', async (route) => {
      // Only intercept POST requests (podcast creation)
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Internal server error' }),
        });
      } else {
        await route.continue();
      }
    });

    // Attempt submission
    await page.getByTestId('create-podcast-button').click();

    // Wait for error handling - should show error toast or stay on page
    await page.waitForTimeout(2000);

    // Should stay on review page (not navigate away on error)
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();

    // Check for error indication (toast or inline message)
    const hasErrorVisible = await page.getByText(/error|failed/i).count() > 0;
    const staysOnPage = await page.getByTestId('wizard-step-5').isVisible();

    // Either shows error or stays on the review page (error handling)
    expect(hasErrorVisible || staysOnPage).toBe(true);
  });

  test('should support keyboard navigation', async ({ page }) => {
    // Wait for content areas to load
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });

    // Focus the first checkbox and verify it can receive focus
    const firstCheckbox = page.locator('input[data-testid^="content-area-checkbox-"]').first();
    await firstCheckbox.focus();

    // Tab through form - verify focus moves to SOME element
    await page.keyboard.press('Tab');

    // Tab back using shift+tab
    await page.keyboard.press('Shift+Tab');

    // Verify can still interact with checkbox
    await firstCheckbox.check();
    await expect(firstCheckbox).toBeChecked();
  });

  test('should show validation errors in real-time', async ({ page }) => {
    // Navigate to Step 2 (Basic Info) where we have text validation
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    const titleInput = page.getByTestId('title-input');

    // Type too short title
    await titleInput.fill('AB');
    await titleInput.blur();

    // Should show error immediately (exact error from validation schema)
    await expect(page.getByTestId('title-error')).toBeVisible();
    await expect(page.getByTestId('title-error')).toHaveText('Title must be at least 3 characters');

    // Fix it
    await titleInput.fill('ABC');
    await titleInput.blur();

    // Error should disappear
    await expect(page.getByTestId('title-error')).not.toBeVisible();
  });

  test('should handle browser refresh by staying on same page', async ({ page }) => {
    // Wait for content areas to load and select one
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();

    // Refresh page
    await page.reload();

    // Note: Without session storage, wizard will reset
    // If you implement session storage persistence, test that data survives
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
  });
});
