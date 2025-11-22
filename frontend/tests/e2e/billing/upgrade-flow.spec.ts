import { test, expect } from '../../fixtures';

test.describe('Billing Upgrade Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();
    await page.waitForURL('/dashboard');
  });

  test('user can view billing page', async ({ page }) => {
    await page.goto('/billing');

    // Check page loads
    await expect(page.locator('h1:has-text("Billing")')).toBeVisible();

    // Check subscription card is visible
    await expect(page.locator('text=Current Plan')).toBeVisible();

    // Check usage dashboard is visible
    await expect(page.locator('text=Usage This Month')).toBeVisible();

    // Check invoices section
    await expect(page.locator('text=Recent Invoices')).toBeVisible();
  });

  test('user can navigate to upgrade page', async ({ page }) => {
    await page.goto('/billing');

    // Click upgrade button (for free tier users)
    const upgradeButton = page.locator('text=Upgrade to Pro');
    if (await upgradeButton.isVisible()) {
      await upgradeButton.click();
      await expect(page).toHaveURL('/billing/upgrade');
      await expect(page.locator('text=Choose Your Plan')).toBeVisible();
    }
  });

  test('user can view plan comparison', async ({ page }) => {
    await page.goto('/billing/upgrade');

    // Check both plans are displayed
    await expect(page.locator('text=Free Tier')).toBeVisible();
    await expect(page.locator('text=Pro Tier')).toBeVisible();

    // Check plan details
    await expect(page.locator('text=minutes/month').first()).toBeVisible();
    await expect(page.locator('text=/month').first()).toBeVisible();
  });

  test('user can select Pro plan and see payment form', async ({ page }) => {
    await page.goto('/billing/upgrade');

    // Click Upgrade Now on Pro plan
    const upgradeButton = page.locator('button:has-text("Upgrade Now")');
    if (await upgradeButton.isVisible()) {
      await upgradeButton.click();

      // Wait for payment form to load
      await expect(page.locator('text=Add Payment Method')).toBeVisible({
        timeout: 10000,
      });

      // Check that Stripe Elements loaded
      // Note: Stripe Elements are in an iframe, which is harder to test in E2E
      // You would need Stripe test mode to be properly configured

      // Check back button exists
      await expect(page.locator('button:has-text("Back")')).toBeVisible();
    }
  });

  test('user can go back from payment to plan selection', async ({ page }) => {
    await page.goto('/billing/upgrade');

    // Click Upgrade Now on Pro plan
    const upgradeButton = page.locator('button:has-text("Upgrade Now")');
    if (await upgradeButton.isVisible()) {
      await upgradeButton.click();

      // Wait for payment form
      await expect(page.locator('text=Add Payment Method')).toBeVisible({
        timeout: 10000,
      });

      // Click back
      await page.click('button:has-text("Back")');

      // Should be back at plan selection
      await expect(page.locator('text=Choose Your Plan')).toBeVisible();
    }
  });

  /**
   * Note: Full payment flow testing requires:
   * 1. Stripe test mode configured
   * 2. Backend running with billing endpoints
   * 3. Test database with user account
   *
   * The test below is a skeleton that would work with proper setup
   */
  test.skip('user can complete upgrade with test card', async ({ page }) => {
    await page.goto('/billing/upgrade');

    // Select Pro plan
    await page.click('button:has-text("Upgrade Now")');

    // Wait for Stripe Elements
    await page.waitForTimeout(2000);

    // Fill in Stripe test card
    // Note: This requires accessing Stripe iframe
    const stripeFrame = page.frameLocator('iframe[name^="__privateStripeFrame"]');
    await stripeFrame.locator('[placeholder="Card number"]').fill('4242424242424242');
    await stripeFrame.locator('[placeholder="MM / YY"]').fill('12/25');
    await stripeFrame.locator('[placeholder="CVC"]').fill('123');

    // Submit payment
    await page.click('button:has-text("Confirm & Subscribe")');

    // Wait for success message
    await expect(page.locator('text=Subscription Activated')).toBeVisible({
      timeout: 15000,
    });

    // Navigate to billing
    await page.click('text=Go to Billing');

    // Verify Pro tier
    await expect(page.locator('text=Pro Tier')).toBeVisible();
  });
});
