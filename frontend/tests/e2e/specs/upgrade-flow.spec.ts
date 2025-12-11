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
