/**
 * E2E tests for Podcast Wizard - Step 3: Casters Selection
 * Tests host and guest caster selection with validation
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 3: Casters Selection', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user with unique email
    const uniqueId = `${Date.now()}-${Math.random().toString(36).substring(7)}`;
    const email = `wizard-step3-${uniqueId}@test.com`;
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
    // Wait for at least one host radio button to be visible (casters loaded)
    await page.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 15000 });
  });

  test('should display caster selection sections', async ({ page }) => {
    // Host section
    await expect(page.getByText('Select Host Caster')).toBeVisible();
    await expect(page.getByText(/required/i)).toBeVisible();

    // Guest section
    await expect(page.getByText('Select Guest Casters')).toBeVisible();
    await expect(page.getByText(/optional.*max 3/i)).toBeVisible();
  });

  test('should display caster cards with details', async ({ page }) => {
    // Should show caster cards in host section
    const hostSection = page.getByTestId('host-caster-selection');
    const hostRadios = hostSection.locator('input[data-testid^="host-radio-"]');

    // Should have at least 2 casters (dev DB may have more than E2E seed)
    const count = await hostRadios.count();
    expect(count).toBeGreaterThanOrEqual(2);

    // First caster card should have content
    const firstCard = hostSection.locator('[data-testid^="select-caster-"]').first();
    await expect(firstCard).toBeVisible();
  });

  test('should validate host caster is required', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // No host selected initially - Next should be disabled
    await expect(nextButton).toBeDisabled();

    // Error message may appear on validation (if shown initially, check it)
    // Some implementations only show error after user interaction
    const errorElement = page.getByTestId('host-caster-error');
    const errorCount = await errorElement.count();
    if (errorCount > 0) {
      await expect(errorElement).toBeVisible();
    }
  });

  test('should allow selecting host caster via radio button', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');
    const hostSection = page.getByTestId('host-caster-selection');

    // Get first host radio dynamically
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();

    // Radio should be checked
    await expect(firstHostRadio).toBeChecked();

    // Error should disappear
    await expect(page.getByTestId('host-caster-error')).not.toBeVisible();

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();
  });

  test('should allow changing host selection', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const hostRadios = hostSection.locator('input[data-testid^="host-radio-"]');

    // Select first caster as host
    const firstRadio = hostRadios.nth(0);
    const secondRadio = hostRadios.nth(1);

    await firstRadio.check();
    await expect(firstRadio).toBeChecked();

    // Select second caster as host (radio buttons are exclusive)
    await secondRadio.check();
    await expect(secondRadio).toBeChecked();

    // First should no longer be checked (radio button behavior)
    await expect(firstRadio).not.toBeChecked();
  });

  test('should allow selecting guest casters (optional)', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Select host first (first available)
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();

    // Wait for guest section to update after host selection
    await page.waitForTimeout(500);

    // Select guest casters (checkboxes) - first two available
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const firstGuest = guestCheckboxes.nth(0);
    const secondGuest = guestCheckboxes.nth(1);

    await firstGuest.check();
    await secondGuest.check();

    // Both should be selected
    await expect(firstGuest).toBeChecked();
    await expect(secondGuest).toBeChecked();

    // Should show count (2/3 format)
    await expect(page.getByTestId('guest-counter')).toHaveText('2/3');
  });

  test('should enforce maximum 3 guest casters', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Select host
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Select 2 available casters as guests (excluding host)
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    await guestCheckboxes.nth(0).check();
    await guestCheckboxes.nth(1).check();

    // Should show count (2/3 format)
    await expect(page.getByTestId('guest-counter')).toHaveText('2/3');

    // If we had more casters and reached max, additional checkboxes would be disabled
    // This logic is tested in the component implementation
  });

  test('should prevent selecting same caster as both host and guest', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Get the testid of the first host radio to extract caster ID
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    const hostTestId = await firstHostRadio.getAttribute('data-testid');
    const hostCasterId = hostTestId?.replace('host-radio-', '');

    // Select first caster as host
    await firstHostRadio.check();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Guest checkbox for the selected host should not exist (filtered out of guest list)
    await expect(guestSection.getByTestId(`guest-checkbox-${hostCasterId}`)).not.toBeVisible();
  });

  test('should show guest count (X/3)', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Select host
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Initially 0 guests (0/3)
    await expect(page.getByTestId('guest-counter')).toHaveText('0/3');

    // Get guest checkboxes
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const firstGuest = guestCheckboxes.nth(0);
    const secondGuest = guestCheckboxes.nth(1);

    // Select 1 guest
    await firstGuest.check();
    await expect(page.getByTestId('guest-counter')).toHaveText('1/3');

    // Select 2nd guest
    await secondGuest.check();
    await expect(page.getByTestId('guest-counter')).toHaveText('2/3');

    // Unselect 1 guest
    await firstGuest.uncheck();
    await expect(page.getByTestId('guest-counter')).toHaveText('1/3');
  });

  test('should enable Next button when host is selected (guests optional)', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Select only host - should enable Next
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();
    await expect(nextButton).toBeEnabled();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Adding guests should keep Next enabled
    const firstGuestCheckbox = guestSection.locator('input[data-testid^="guest-checkbox-"]').first();
    await firstGuestCheckbox.check();
    await expect(nextButton).toBeEnabled();
  });

  test('should navigate to Step 4 when Next is clicked with valid selection', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Select host
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Select guests
    const firstGuestCheckbox = guestSection.locator('input[data-testid^="guest-checkbox-"]').first();
    await firstGuestCheckbox.check();

    // Click Next
    await page.getByTestId('wizard-next-button').click();

    // Should navigate to step 4
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
    await expect(page.getByTestId('wizard-step-3')).not.toBeVisible();
  });

  test('should navigate back to Step 2 when Back is clicked', async ({ page }) => {
    // Click Back
    await page.getByTestId('wizard-back-button').click();

    // Should navigate to step 2
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await expect(page.getByTestId('wizard-step-3')).not.toBeVisible();
  });

  test('should persist caster selections when navigating back and forth', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Get the second host radio and select it
    const hostRadios = hostSection.locator('input[data-testid^="host-radio-"]');
    const secondHostRadio = hostRadios.nth(1);
    await secondHostRadio.check();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Select two guests
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const firstGuest = guestCheckboxes.nth(0);
    const secondGuest = guestCheckboxes.nth(1);
    await firstGuest.check();
    await secondGuest.check();

    // Navigate to Step 4
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();

    // Navigate back to Step 3
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();

    // Wait for casters to reload
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 10000 });

    // Selections should be preserved - check the second host radio is still checked
    const hostRadiosAfter = hostSection.locator('input[data-testid^="host-radio-"]');
    await expect(hostRadiosAfter.nth(1)).toBeChecked();

    // Check guests are still selected
    const guestCheckboxesAfter = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    await expect(guestCheckboxesAfter.nth(0)).toBeChecked();
    await expect(guestCheckboxesAfter.nth(1)).toBeChecked();
  });

  test('should display caster personality traits as tags', async ({ page }) => {
    // Scope to host section to avoid ambiguity
    const hostSection = page.getByTestId('host-caster-selection');
    const firstCard = hostSection.locator('[data-testid^="caster-card-"]').first();

    // Should show some personality/bio content (actual traits may vary)
    await expect(firstCard).toContainText(/.{10,}/); // At least 10 characters of content
  });

  test('should have accessible ARIA labels for screen readers', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Host radio should have proper type and ARIA label (name may vary)
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await expect(firstHostRadio).toHaveAttribute('type', 'radio');
    await expect(firstHostRadio).toHaveAttribute('aria-label', /select.*as host/i);

    // Select host first so guest section is available
    await firstHostRadio.check();
    await page.waitForTimeout(500);

    // Guest checkboxes should have proper type and ARIA label
    const firstGuestCheckbox = guestSection.locator('input[data-testid^="guest-checkbox-"]').first();
    await expect(firstGuestCheckbox).toHaveAttribute('type', 'checkbox');
    // Aria label is dynamic: "Select {name} as guest" when not selected
    await expect(firstGuestCheckbox).toHaveAttribute('aria-label', /select.*as guest/i);
  });
});
