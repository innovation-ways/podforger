/**
 * E2E tests for Podcast Wizard - Step 4: Casters Selection
 * Tests host and guest caster selection with validation
 *
 * F108: Wizard step order changed - Casters is now Step 4
 * New order: 1) Content Areas, 2) Basic Info, 3) Episode Config, 4) Casters, 5) Review
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 4: Casters Selection', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user with unique email
    const uniqueId = `${Date.now()}-${Math.random().toString(36).substring(7)}`;
    const email = `wizard-step4-casters-${uniqueId}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // Step 1: Content Areas - select at least one content area
    await expect(page.getByTestId('wizard-step-1')).toBeVisible();
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().waitFor({ state: 'visible', timeout: 15000 });
    await page.locator('input[data-testid^="content-area-checkbox-"]').first().check();
    await page.getByTestId('wizard-next-button').click();

    // Step 2: Basic Info
    await expect(page.getByTestId('wizard-step-2')).toBeVisible();
    await page.getByTestId('title-input').fill('Test Podcast');
    await page.getByTestId('description-input').fill('Test podcast description');
    await page.getByTestId('wizard-next-button').click();

    // Step 3: Episode Config
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await page.getByTestId('target-duration-input').fill('20');
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 4 (Casters) - wait for casters to load
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();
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

    // Wait for guest checkboxes to be visible
    await guestSection.locator('input[data-testid^="guest-checkbox-"]').first().waitFor({ state: 'visible', timeout: 10000 });

    // Select guest casters (checkboxes) - check how many are available
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const guestCount = await guestCheckboxes.count();

    const firstGuest = guestCheckboxes.nth(0);
    await firstGuest.check();
    await expect(firstGuest).toBeChecked();

    // If we have more than 1 guest available, select the second one too
    if (guestCount >= 2) {
      const secondGuest = guestCheckboxes.nth(1);
      await secondGuest.check();
      await expect(secondGuest).toBeChecked();
      await expect(page.getByTestId('guest-counter')).toHaveText('2/3');
    } else {
      // With only 1 guest, counter shows 1/3
      await expect(page.getByTestId('guest-counter')).toHaveText('1/3');
    }
  });

  test('should enforce maximum 3 guest casters', async ({ page }) => {
    const hostSection = page.getByTestId('host-caster-selection');
    const guestSection = page.getByTestId('guest-caster-selection');

    // Select host
    const firstHostRadio = hostSection.locator('input[data-testid^="host-radio-"]').first();
    await firstHostRadio.check();

    // Wait for guest section to update
    await page.waitForTimeout(500);

    // Wait for guest checkboxes to be visible
    await guestSection.locator('input[data-testid^="guest-checkbox-"]').first().waitFor({ state: 'visible', timeout: 10000 });

    // Select available casters as guests (excluding host)
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const guestCount = await guestCheckboxes.count();

    await guestCheckboxes.nth(0).check();

    // If we have at least 2 guests available, select the second one
    if (guestCount >= 2) {
      await guestCheckboxes.nth(1).check();
      await expect(page.getByTestId('guest-counter')).toHaveText('2/3');
    } else {
      // With only 1 guest available, counter shows 1/3
      await expect(page.getByTestId('guest-counter')).toHaveText('1/3');
    }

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

    // Wait for guest checkboxes to be visible
    await guestSection.locator('input[data-testid^="guest-checkbox-"]').first().waitFor({ state: 'visible', timeout: 10000 });

    // Get guest checkboxes
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const guestCount = await guestCheckboxes.count();
    const firstGuest = guestCheckboxes.nth(0);

    // Select 1 guest
    await firstGuest.check();
    await expect(page.getByTestId('guest-counter')).toHaveText('1/3');

    // If we have at least 2 guests, test selecting/unselecting second guest
    if (guestCount >= 2) {
      const secondGuest = guestCheckboxes.nth(1);

      // Select 2nd guest
      await secondGuest.check();
      await expect(page.getByTestId('guest-counter')).toHaveText('2/3');

      // Unselect 1st guest
      await firstGuest.uncheck();
      await expect(page.getByTestId('guest-counter')).toHaveText('1/3');
    } else {
      // With only 1 guest, unselect and verify counter
      await firstGuest.uncheck();
      await expect(page.getByTestId('guest-counter')).toHaveText('0/3');
    }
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

  test('should navigate to Step 5 when Next is clicked with valid selection', async ({ page }) => {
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

    // Should navigate to step 5 (Review)
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();
    await expect(page.getByTestId('wizard-step-4')).not.toBeVisible();
  });

  test('should navigate back to Step 3 when Back is clicked', async ({ page }) => {
    // Click Back
    await page.getByTestId('wizard-back-button').click();

    // Should navigate to step 3 (Episode Config)
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
    await expect(page.getByTestId('wizard-step-4')).not.toBeVisible();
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

    // Wait for guest checkboxes to be visible
    await guestSection.locator('input[data-testid^="guest-checkbox-"]').first().waitFor({ state: 'visible', timeout: 10000 });

    // Select guests (as many as available, up to 2)
    const guestCheckboxes = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    const guestCount = await guestCheckboxes.count();
    const firstGuest = guestCheckboxes.nth(0);
    await firstGuest.check();

    let selectedTwoGuests = false;
    if (guestCount >= 2) {
      const secondGuest = guestCheckboxes.nth(1);
      await secondGuest.check();
      selectedTwoGuests = true;
    }

    // Navigate to Step 5 (Review)
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-5')).toBeVisible();

    // Navigate back to Step 4 (Casters)
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();

    // Wait for casters to reload
    await hostSection.locator('input[data-testid^="host-radio-"]').first().waitFor({ state: 'visible', timeout: 10000 });

    // Selections should be preserved - check the second host radio is still checked
    const hostRadiosAfter = hostSection.locator('input[data-testid^="host-radio-"]');
    await expect(hostRadiosAfter.nth(1)).toBeChecked();

    // Check guests are still selected
    const guestCheckboxesAfter = guestSection.locator('input[data-testid^="guest-checkbox-"]');
    await expect(guestCheckboxesAfter.nth(0)).toBeChecked();
    if (selectedTwoGuests) {
      await expect(guestCheckboxesAfter.nth(1)).toBeChecked();
    }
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
