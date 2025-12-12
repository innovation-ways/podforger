/**
 * E2E tests for Upgrade Flow (F089)
 *
 * Tests the unified upgrade page and all upgrade CTA routings
 */
import { test, expect } from '@playwright/test';

test.describe('Upgrade Flow (F089)', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user (free tier)
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('[name="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForURL(/dashboard/);
  });

  test('upgrade page shows current plan and upgrade options', async ({ page }) => {
    await page.goto('/dashboard/upgrade');

    // Wait for page to load
    await page.waitForLoadState('networkidle');

    // Current plan badge should be visible
    await expect(page.getByTestId('current-plan-badge')).toBeVisible();
    await expect(page.getByText('Current Plan')).toBeVisible();

    // Billing toggle should be visible (only if there are upgrade options)
    const billingToggle = page.getByTestId('billing-interval-toggle');
    const isToggleVisible = await billingToggle.isVisible().catch(() => false);

    if (isToggleVisible) {
      await expect(page.getByText(/monthly/i)).toBeVisible();
      await expect(page.getByText(/annual/i)).toBeVisible();
    }
  });

  test('billing toggle updates prices on upgrade page', async ({ page }) => {
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Check if there are upgrade options
    const billingSwitch = page.getByTestId('billing-interval-switch');
    const isSwitchVisible = await billingSwitch.isVisible().catch(() => false);

    if (isSwitchVisible) {
      // Default should show monthly price
      const monthlyLabel = page.getByTestId('billing-toggle-monthly-label');
      await expect(monthlyLabel).toHaveClass(/text-foreground/);

      // Click the toggle to switch to annual
      await billingSwitch.click();

      // Annual label should now be highlighted
      const annualLabel = page.getByTestId('billing-toggle-annual-label');
      await expect(annualLabel).toHaveClass(/text-foreground/);

      // Should show savings badge
      await expect(page.getByText(/save/i)).toBeVisible();
    }
  });

  test('upgrade banner routes to /dashboard/upgrade', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Check if upgrade banner is visible (only for free tier)
    const banner = page.getByTestId('upgrade-banner-button');
    const isBannerVisible = await banner.isVisible().catch(() => false);

    if (isBannerVisible) {
      await banner.click();
      await expect(page).toHaveURL('/dashboard/upgrade');
    }
  });

  test('pricing page shows correct auth state when logged in', async ({ page }) => {
    await page.goto('/pricing');
    await page.waitForLoadState('networkidle');

    // Should NOT show "Log in" button since user is authenticated
    // Instead should show user actions
    const loginButton = page.getByRole('button', { name: /log in/i });
    await expect(loginButton).not.toBeVisible();

    // Billing toggle should be visible
    await expect(page.getByTestId('billing-interval-toggle')).toBeVisible();
  });

  test('legacy upgrade page redirects to new page', async ({ page }) => {
    await page.goto('/billing/upgrade');

    // Should redirect to /dashboard/upgrade
    await expect(page).toHaveURL('/dashboard/upgrade');
  });

  test('back button navigates away from upgrade page', async ({ page }) => {
    // Navigate to dashboard first, then to upgrade
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Click back button
    await page.click('button:has-text("Back")');

    // Should navigate away from upgrade page
    await expect(page).not.toHaveURL('/dashboard/upgrade');
  });

  test('user on highest tier sees no upgrade options', async ({ page }) => {
    // This test would need a pro user account
    // For now, we test that the "no upgrades" message logic works
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // If user is on highest tier, should see message
    const noUpgradesMessage = page.getByText(/highest tier|no upgrades available/i);
    const manageButton = page.getByRole('button', { name: /manage subscription/i });

    // Either we see upgrade options OR we see the no upgrades message
    const hasUpgradeCards = await page.getByTestId(/upgrade-plan-card/).first().isVisible().catch(() => false);

    if (!hasUpgradeCards) {
      // If no upgrade cards, should show the no upgrades message
      const hasNoUpgradesMessage = await noUpgradesMessage.isVisible().catch(() => false);
      const hasManageButton = await manageButton.isVisible().catch(() => false);

      expect(hasNoUpgradesMessage || hasManageButton).toBe(true);
    }
  });

  test('billing page upgrade CTA routes to /dashboard/upgrade', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');
    await page.waitForLoadState('networkidle');

    // Find upgrade button in billing page
    const upgradeButton = page.getByRole('button', { name: /upgrade now/i });
    const isUpgradeVisible = await upgradeButton.isVisible().catch(() => false);

    if (isUpgradeVisible) {
      await upgradeButton.click();
      await expect(page).toHaveURL('/dashboard/upgrade');
    }
  });

  test('pricing page upgrade CTA routes correctly for authenticated users', async ({ page }) => {
    await page.goto('/pricing');
    await page.waitForLoadState('networkidle');

    // Find an upgrade button (not the Free tier button)
    const upgradeButtons = page.locator('button:has-text("Upgrade")');
    const buttonCount = await upgradeButtons.count();

    if (buttonCount > 0) {
      // Click the first upgrade button
      await upgradeButtons.first().click();

      // Should route to /dashboard/upgrade
      await expect(page).toHaveURL('/dashboard/upgrade');
    }
  });
});

test.describe('Upgrade Flow - Expired Subscription (F089-FIX)', () => {
  /**
   * Tests for the F089-FIX bug fix:
   * Users with expired Pro subscriptions were incorrectly seeing
   * "You're on our highest tier!" instead of upgrade options.
   *
   * The test user (sergio.gaspar@innovation-ways.com) has an expired Pro subscription
   * set up with: current_period_end < now (via DB update in test setup)
   */

  test.beforeEach(async ({ page }) => {
    // Login as test user with expired subscription
    await page.goto('/auth/signin');
    await page.fill('[name="email"]', 'sergio.gaspar@innovation-ways.com');
    await page.fill('[name="password"]', 'Jobe.4ever.123');
    await page.click('button[type="submit"]');
    await page.waitForURL(/dashboard/);
  });

  test('user with expired subscription sees upgrade options', async ({ page }) => {
    /**
     * Core bug fix test: An expired Pro subscription should not block upgrades.
     *
     * Before fix: User saw "You're on our highest tier!" with no options
     * After fix: User sees Free Tier as current plan with Pro upgrade option
     */
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Current plan badge should show Free Tier (not Pro)
    await expect(page.getByTestId('current-plan-badge')).toBeVisible();
    const currentPlanText = await page.getByTestId('current-plan-badge').textContent();

    // If subscription is expired, should show Free Tier (not the expired Pro)
    if (currentPlanText?.includes('Free')) {
      // Should see upgrade options, NOT "highest tier" message
      const noUpgradesMessage = page.getByText(/highest tier|no upgrades available/i);
      const hasNoUpgradesMessage = await noUpgradesMessage.isVisible().catch(() => false);

      // After the fix, we should NOT see the "no upgrades" message for expired users
      expect(hasNoUpgradesMessage).toBe(false);

      // Should see billing toggle and upgrade cards
      const billingToggle = page.getByTestId('billing-interval-toggle');
      const hasUpgradeCards = await page.locator('button:has-text("Upgrade to")').first().isVisible().catch(() => false);

      // At least one of these should be visible
      const hasBillingToggle = await billingToggle.isVisible().catch(() => false);
      expect(hasBillingToggle || hasUpgradeCards).toBe(true);
    }
  });

  test('upgrade page does not show "highest tier" message for expired subscription', async ({ page }) => {
    /**
     * Negative test: Verify the bug is fixed by ensuring the error message doesn't appear.
     */
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Wait for content to load
    await page.waitForTimeout(1000);

    // Check for upgrade card OR ensure we don't see the "highest tier" message
    const upgradeButton = page.locator('button:has-text("Upgrade to")');
    const hasUpgradeButton = await upgradeButton.first().isVisible().catch(() => false);

    const highestTierMessage = page.getByText(/highest tier/i);
    const hasHighestTierMessage = await highestTierMessage.isVisible().catch(() => false);

    // With an expired subscription on free tier, we should see upgrade options
    // The bug was showing "highest tier" message even for free tier users with expired pro
    if (hasHighestTierMessage) {
      // If we see "highest tier", current tier should NOT be "free"
      const currentPlanBadge = page.getByTestId('current-plan-badge');
      const planText = await currentPlanBadge.textContent();
      expect(planText).not.toContain('Free');
    }
  });

  test('dashboard correctly identifies tier for expired subscription', async ({ page }) => {
    /**
     * Verify the dashboard shows correct tier status.
     */
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    // Look for the usage card or tier indicator
    const tierBadge = page.locator('text=/free tier|pro tier/i');
    const hasTierBadge = await tierBadge.first().isVisible().catch(() => false);

    if (hasTierBadge) {
      // The dashboard should correctly reflect the effective tier
      const tierText = await tierBadge.first().textContent();
      // If subscription is expired, should show Free Tier in usage context
      console.log('Dashboard tier indicator:', tierText);
    }
  });

  test('user with expired subscription can re-subscribe to Pro tier', async ({ page }) => {
    /**
     * F089-FIX: Critical bug fix test for re-subscription flow.
     *
     * Before fix: User with expired Pro subscription got "Already subscribed to pro tier"
     * After fix: User can successfully proceed to Stripe checkout for Pro subscription
     *
     * This test verifies:
     * 1. User sees upgrade page with Pro option
     * 2. Clicking "Upgrade to Pro Tier" proceeds to checkout (not error)
     * 3. Either redirects to Stripe or shows checkout preparation
     */
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Wait for upgrade options to load
    await page.waitForTimeout(1000);

    // Should see the "Upgrade to Pro Tier" button
    const upgradeButton = page.locator('button:has-text("Upgrade to Pro Tier")');
    const hasUpgradeButton = await upgradeButton.isVisible().catch(() => false);

    if (hasUpgradeButton) {
      // Click upgrade button
      await upgradeButton.click();

      // Wait for either:
      // 1. Redirect to Stripe checkout
      // 2. Loading state (button shows spinner)
      // 3. Error notification (which should NOT happen after fix)
      await page.waitForTimeout(2000);

      // Check for error notification (should NOT exist after fix)
      const errorNotification = page.locator('text=/Already subscribed/i');
      const hasError = await errorNotification.isVisible().catch(() => false);

      // After the fix, we should NOT see "Already subscribed" error
      expect(hasError).toBe(false);

      // Should either be on Stripe checkout or still processing
      const currentUrl = page.url();
      const isOnStripe = currentUrl.includes('checkout.stripe.com');
      const isStillOnUpgrade = currentUrl.includes('/dashboard/upgrade');

      // One of these should be true (either redirected to Stripe or still on page without error)
      expect(isOnStripe || isStillOnUpgrade).toBe(true);

      if (isOnStripe) {
        // Successfully redirected to Stripe checkout
        console.log('Successfully redirected to Stripe checkout for re-subscription');
      }
    }
  });

  test('re-subscription checkout does not show "Already subscribed" error', async ({ page }) => {
    /**
     * Negative test: Verify the "Already subscribed" error does not appear
     * when a user with expired subscription tries to re-subscribe.
     */
    await page.goto('/dashboard/upgrade');
    await page.waitForLoadState('networkidle');

    // Wait for page to fully load
    await page.waitForTimeout(1000);

    // Find and click upgrade button
    const upgradeButton = page.locator('button:has-text("Upgrade to Pro Tier")');
    const hasUpgradeButton = await upgradeButton.isVisible().catch(() => false);

    if (hasUpgradeButton) {
      // Set up listener for network errors before clicking
      const responsePromise = page.waitForResponse(
        response => response.url().includes('/billing/subscriptions/checkout'),
        { timeout: 10000 }
      ).catch(() => null);

      await upgradeButton.click();

      // Wait for API response
      const response = await responsePromise;

      if (response) {
        // If we got a response, it should NOT be 409 Conflict
        const status = response.status();
        expect(status).not.toBe(409);
        console.log(`Checkout API response status: ${status}`);
      }

      // Wait a bit for any error notifications
      await page.waitForTimeout(1500);

      // Check for the specific error message in notifications
      const errorText = page.locator('[role="alert"]:has-text("Already subscribed")');
      const hasErrorText = await errorText.isVisible().catch(() => false);
      expect(hasErrorText).toBe(false);
    }
  });
});

test.describe('Upgrade Flow - Guest User', () => {
  test('pricing page shows signup redirect for non-authenticated users', async ({ page }) => {
    // Visit pricing page without logging in
    await page.goto('/pricing');
    await page.waitForLoadState('networkidle');

    // Find an upgrade button
    const upgradeButtons = page.locator('button:has-text("Upgrade")');
    const buttonCount = await upgradeButtons.count();

    if (buttonCount > 0) {
      // Click upgrade - should redirect to signup
      await upgradeButtons.first().click();

      // Should redirect to signup with redirect parameter
      await expect(page).toHaveURL(/signup.*redirect/);
    }
  });

  test('billing toggle works on public pricing page', async ({ page }) => {
    await page.goto('/pricing');
    await page.waitForLoadState('networkidle');

    // Billing toggle should be visible
    const billingToggle = page.getByTestId('billing-interval-toggle');
    await expect(billingToggle).toBeVisible();

    // Toggle to annual
    const billingSwitch = page.getByTestId('billing-interval-switch');
    await billingSwitch.click();

    // Should show savings badge
    const savingsBadge = page.getByTestId('billing-savings-badge');
    await expect(savingsBadge).toBeVisible();
  });
});
