/**
 * E2E Test: Complete Stripe Checkout Flow
 *
 * This test verifies the full payment flow from upgrade page through
 * Stripe checkout completion and back to the app with subscription created.
 *
 * Prerequisites:
 * - Backend running with Stripe webhook forwarding
 * - Run: stripe listen --forward-to localhost:8000/api/v1/webhooks/stripe
 *
 * IMPORTANT: These tests require real Stripe integration and are SKIPPED
 * in the standard E2E test environment which uses mock APIs.
 * Run manually with: npx playwright test stripe-checkout-complete.spec.ts
 */
import { test, expect } from '@playwright/test';

// Skip these tests by default - they require real Stripe integration
// To run: STRIPE_ENABLED=true npx playwright test stripe-checkout-complete.spec.ts
const STRIPE_ENABLED = process.env.STRIPE_ENABLED === 'true';

test.describe('Stripe Checkout Complete Flow', () => {
  // Skip all tests if Stripe is not enabled
  test.skip(!STRIPE_ENABLED, 'Stripe integration not enabled - set STRIPE_ENABLED=true to run');

  // Use longer timeout for Stripe checkout pages
  test.setTimeout(120000);

  test('complete Pro upgrade via Stripe Checkout creates subscription', async ({
    page,
  }) => {
    // Step 1: Login
    console.log('Step 1: Logging in...');
    await page.goto('/auth/signin');
    await page.waitForLoadState('networkidle');

    // Fill login form (using id selectors)
    await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
    await page.fill('#password', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');

    // Wait for redirect to dashboard
    await page.waitForURL(/dashboard/, { timeout: 30000 });
    console.log('Login successful, on dashboard');

    // Step 2: Navigate to upgrade page
    console.log('Step 2: Navigating to upgrade page...');
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Wait for upgrade options to load
    await expect(page.getByTestId('current-plan-badge')).toBeVisible({
      timeout: 10000,
    });
    console.log('Upgrade page loaded');

    // Step 3: Click upgrade to Pro
    console.log('Step 3: Clicking upgrade to Pro...');
    const proCard = page.getByTestId('upgrade-plan-card-pro');
    await expect(proCard).toBeVisible({ timeout: 10000 });

    // Click the upgrade button inside the Pro card
    const upgradeButton = proCard.getByRole('button', {
      name: /upgrade to pro/i,
    });
    await expect(upgradeButton).toBeVisible();
    await upgradeButton.click();

    // Step 4: Wait for redirect to Stripe Checkout
    console.log('Step 4: Waiting for Stripe Checkout redirect...');
    await page.waitForURL(/checkout\.stripe\.com/, { timeout: 30000 });
    console.log('On Stripe Checkout page');

    // Step 5: Fill Stripe Checkout form
    console.log('Step 5: Filling Stripe Checkout form...');

    // Wait for Stripe page to load (don't use networkidle - Stripe never goes idle)
    await page.waitForLoadState('domcontentloaded');

    // Wait for the card number input to be visible
    const cardNumberInput = page.locator('input[placeholder*="1234"]');
    await cardNumberInput.waitFor({ state: 'visible', timeout: 30000 });
    console.log('Card number field visible');

    // Fill card number (Stripe test card)
    await cardNumberInput.fill('4242424242424242');
    console.log('Card number filled');

    // Fill expiry date
    const expiryInput = page.locator('input[placeholder="MM / YY"]');
    await expiryInput.fill('12/30');
    console.log('Expiry filled');

    // Fill CVC
    const cvcInput = page.locator('input[placeholder="CVC"]');
    await cvcInput.fill('123');
    console.log('CVC filled');

    // Fill cardholder name
    const nameInput = page.locator('input[placeholder*="name on card"]');
    await nameInput.fill('Test User');
    console.log('Cardholder name filled');

    console.log('Card details filled');

    // Step 6: Submit payment
    console.log('Step 6: Submitting payment...');
    // Button text is "Pay and subscribe"
    const submitButton = page.getByRole('button', { name: /pay and subscribe/i });
    await submitButton.waitFor({ state: 'visible', timeout: 10000 });
    await submitButton.click();
    console.log('Payment submitted');

    // Step 7: Wait for redirect back to our app
    console.log('Step 7: Waiting for redirect back to app...');
    await page.waitForURL(/localhost:3000.*success=true/, { timeout: 60000 });
    console.log('Redirected back to app with success');

    // Step 8: Verify subscription was created
    console.log('Step 8: Verifying subscription...');

    // Navigate to billing page to check subscription status
    await page.goto('/dashboard/settings/billing');
    await page.waitForLoadState('networkidle');

    // Check for Pro tier indication - use specific heading selector
    const proTierHeading = page.getByRole('heading', { name: /pro tier/i });
    await expect(proTierHeading).toBeVisible({ timeout: 10000 });

    // Check for active subscription indicator
    const activeSubscription = page.getByText(/currently active/i);
    await expect(activeSubscription).toBeVisible({ timeout: 10000 });

    console.log('✅ Test passed: Subscription created successfully!');
  });

  test('cancelled checkout returns to upgrade page', async ({ page }) => {
    // Login
    await page.goto('/auth/signin');
    await page.waitForLoadState('networkidle');
    await page.fill('#email', 'sergio.gaspar@innovation-ways.com');
    await page.fill('#password', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForURL(/dashboard/, { timeout: 30000 });

    // Go to upgrade page
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Click upgrade
    const proCard = page.getByTestId('upgrade-plan-card-pro');
    const upgradeButton = proCard.getByRole('button', {
      name: /upgrade to pro/i,
    });
    await upgradeButton.click();

    // Wait for Stripe page
    await page.waitForURL(/checkout\.stripe\.com/, { timeout: 30000 });

    // Click back/cancel on Stripe
    const backLink = page.getByRole('link', { name: /back|cancel/i });
    if (await backLink.isVisible().catch(() => false)) {
      await backLink.click();
    } else {
      // Use browser back
      await page.goBack();
    }

    // Verify return to upgrade page with cancelled param
    await page.waitForURL(/dashboard\/upgrade.*cancelled=true/, {
      timeout: 30000,
    });
    console.log('✅ Cancelled checkout returns correctly');
  });
});
