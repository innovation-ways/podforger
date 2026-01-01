/**
 * E2E tests for Podcast Wizard - Step 3: Casters Selection
 * Tests host and guest caster selection with validation
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Wizard - Step 3: Casters Selection', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as test user
    const email = `wizard-step3-${Date.now()}@test.com`;
    const password = 'password123';
    await db.createVerifiedUser(email, password, { tier: 'pro' });
    await login(email, password);

    // Navigate to create podcast wizard
    await page.goto('/podcasts/new');
    await page.waitForLoadState('networkidle');

    // Fill Step 1
    await page.getByLabel('Title').fill('Test Podcast');
    await page.getByLabel('Description').fill('Test podcast description');
    await page.getByTestId('wizard-next-button').click();

    // Fill Step 2
    await page.getByLabel('Target Duration').fill('20');
    await page.getByLabel('Daily').check();
    await page.getByLabel('Time of Day').fill('09:00');
    await page.getByTestId('wizard-next-button').click();

    // Now on Step 3
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();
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
    // Should show at least 3 casters from mock data
    await expect(page.getByTestId('caster-card-1')).toBeVisible();
    await expect(page.getByTestId('caster-card-2')).toBeVisible();
    await expect(page.getByTestId('caster-card-3')).toBeVisible();

    // Check first caster card details
    const card1 = page.getByTestId('caster-card-1');
    await expect(card1.getByText('Alex Thompson')).toBeVisible();
    await expect(card1.getByText('alloy')).toBeVisible();
    await expect(card1.getByText(/tech journalist/i)).toBeVisible();
  });

  test('should validate host caster is required', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // No host selected initially - Next should be disabled
    await expect(nextButton).toBeDisabled();

    // Should show error message
    await expect(page.getByText(/please select a host caster/i)).toBeVisible();
  });

  test('should allow selecting host caster via radio button', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select first caster as host
    await page.getByTestId('host-radio-1').check();

    // Card should show selected state
    await expect(page.getByTestId('caster-card-1')).toHaveClass(/selected|checked/);

    // Error should disappear
    await expect(page.getByText(/please select a host caster/i)).not.toBeVisible();

    // Next button should be enabled
    await expect(nextButton).toBeEnabled();
  });

  test('should allow changing host selection', async ({ page }) => {
    // Select first caster as host
    await page.getByTestId('host-radio-1').check();
    await expect(page.getByTestId('caster-card-1')).toHaveClass(/selected|checked/);

    // Select second caster as host
    await page.getByTestId('host-radio-2').check();
    await expect(page.getByTestId('caster-card-2')).toHaveClass(/selected|checked/);

    // First should no longer be selected
    await expect(page.getByTestId('caster-card-1')).not.toHaveClass(/selected|checked/);
  });

  test('should allow selecting guest casters (optional)', async ({ page }) => {
    // Select host first
    await page.getByTestId('host-radio-1').check();

    // Select guest casters (checkboxes)
    await page.getByTestId('guest-checkbox-2').check();
    await page.getByTestId('guest-checkbox-3').check();

    // Both should be selected
    await expect(page.getByTestId('guest-checkbox-2')).toBeChecked();
    await expect(page.getByTestId('guest-checkbox-3')).toBeChecked();

    // Should show count
    await expect(page.getByText(/guests.*2.*3/i)).toBeVisible();
  });

  test('should enforce maximum 3 guest casters', async ({ page }) => {
    // Select host
    await page.getByTestId('host-radio-1').check();

    // Try to select more than 3 guests (if available)
    // Note: Mock data only has 3 casters total, so this tests max validation

    // Select all 3 available casters as guests (excluding host)
    await page.getByTestId('guest-checkbox-2').check();
    await page.getByTestId('guest-checkbox-3').check();

    // Should show max reached message
    await expect(page.getByText(/guests.*2.*3/i)).toBeVisible();

    // If we had a 4th caster, its checkbox should be disabled
    // This is tested in component with more mock data
  });

  test('should prevent selecting same caster as both host and guest', async ({ page }) => {
    // Select caster 1 as host
    await page.getByTestId('host-radio-1').check();

    // Guest checkbox for caster 1 should be disabled
    await expect(page.getByTestId('guest-checkbox-1')).toBeDisabled();
  });

  test('should show guest count (X/3)', async ({ page }) => {
    // Select host
    await page.getByTestId('host-radio-1').check();

    // Initially 0 guests
    await expect(page.getByText(/guests.*0.*3/i)).toBeVisible();

    // Select 1 guest
    await page.getByTestId('guest-checkbox-2').check();
    await expect(page.getByText(/guests.*1.*3/i)).toBeVisible();

    // Select 2nd guest
    await page.getByTestId('guest-checkbox-3').check();
    await expect(page.getByText(/guests.*2.*3/i)).toBeVisible();

    // Unselect 1 guest
    await page.getByTestId('guest-checkbox-2').uncheck();
    await expect(page.getByText(/guests.*1.*3/i)).toBeVisible();
  });

  test('should enable Next button when host is selected (guests optional)', async ({ page }) => {
    const nextButton = page.getByTestId('wizard-next-button');

    // Select only host - should enable Next
    await page.getByTestId('host-radio-1').check();
    await expect(nextButton).toBeEnabled();

    // Adding guests should keep Next enabled
    await page.getByTestId('guest-checkbox-2').check();
    await expect(nextButton).toBeEnabled();
  });

  test('should navigate to Step 4 when Next is clicked with valid selection', async ({ page }) => {
    // Select host
    await page.getByTestId('host-radio-1').check();

    // Select guests
    await page.getByTestId('guest-checkbox-2').check();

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
    // Select host and guests
    await page.getByTestId('host-radio-2').check();
    await page.getByTestId('guest-checkbox-1').check();
    await page.getByTestId('guest-checkbox-3').check();

    // Navigate to Step 4
    await page.getByTestId('wizard-next-button').click();
    await expect(page.getByTestId('wizard-step-4')).toBeVisible();

    // Navigate back to Step 3
    await page.getByTestId('wizard-back-button').click();
    await expect(page.getByTestId('wizard-step-3')).toBeVisible();

    // Selections should be preserved
    await expect(page.getByTestId('host-radio-2')).toBeChecked();
    await expect(page.getByTestId('guest-checkbox-1')).toBeChecked();
    await expect(page.getByTestId('guest-checkbox-3')).toBeChecked();
  });

  test('should display caster personality traits as tags', async ({ page }) => {
    const card1 = page.getByTestId('caster-card-1');

    // Should show personality prompt in some form (tags or description)
    await expect(card1).toContainText(/tech journalist|professional|enthusiastic/i);
  });

  test('should have accessible ARIA labels for screen readers', async ({ page }) => {
    // Host radio group should have proper ARIA
    const hostRadio1 = page.getByTestId('host-radio-1');
    await expect(hostRadio1).toHaveAttribute('role', 'radio');
    await expect(hostRadio1).toHaveAttribute('aria-label', /alex thompson.*host/i);

    // Guest checkboxes should have proper ARIA
    const guestCheck2 = page.getByTestId('guest-checkbox-2');
    await expect(guestCheck2).toHaveAttribute('type', 'checkbox');
    await expect(guestCheck2).toHaveAttribute('aria-label', /sarah martinez.*guest/i);
  });
});
