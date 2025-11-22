import { test, expect } from '../../fixtures';

test.describe('Billing Cancellation Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();
    await page.waitForURL('/dashboard');
  });

  /**
   * Note: This test assumes the user has a Pro subscription
   * Requires backend with billing endpoints and test data
   */
  test.skip('user can cancel Pro subscription', async ({ page }) => {
    await page.goto('/billing');

    // Click Cancel Subscription button
    const cancelButton = page.locator('button:has-text("Cancel Subscription")');

    if (await cancelButton.isVisible()) {
      await cancelButton.click();

      // Dialog should appear
      await expect(page.locator('text=Cancel Subscription').first()).toBeVisible();
      await expect(page.locator('text=Are you sure')).toBeVisible();

      // Check reason options are visible
      await expect(page.locator('text=Too expensive')).toBeVisible();

      // Select a reason
      await page.click('label:has-text("Not using it enough")');

      // Confirm cancellation
      await page.click('button:has-text("Confirm Cancellation")');

      // Success message should appear
      await expect(page.locator('text=Subscription canceled')).toBeVisible({
        timeout: 10000,
      });

      // Subscription card should show expiration message
      await expect(page.locator('text=will end on')).toBeVisible();
    }
  });

  test.skip('user can keep subscription instead of canceling', async ({ page }) => {
    await page.goto('/billing');

    // Click Cancel Subscription button
    const cancelButton = page.locator('button:has-text("Cancel Subscription")');

    if (await cancelButton.isVisible()) {
      await cancelButton.click();

      // Dialog should appear
      await expect(page.locator('text=Cancel Subscription').first()).toBeVisible();

      // Click Keep Subscription
      await page.click('button:has-text("Keep Subscription")');

      // Dialog should close
      await expect(page.locator('text=Are you sure')).not.toBeVisible();

      // Still on Pro plan
      await expect(page.locator('text=Pro Tier')).toBeVisible();
    }
  });
});
