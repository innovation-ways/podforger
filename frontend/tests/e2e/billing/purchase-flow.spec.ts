import { test, expect } from '../../fixtures';

test.describe('A La Carte Purchase Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('/login');
    await page.getByTestId('email-input').fill('test@example.com');
    await page.getByTestId('password-input').fill('password123');
    await page.getByTestId('login-button').click();
    await page.waitForURL('/dashboard');
  });

  test('user can open minute purchase modal', async ({ page }) => {
    await page.goto('/billing');

    // Click Buy More Minutes button
    await page.click('text=Buy More Minutes');

    // Modal should appear
    await expect(page.locator('text=Buy More Minutes').first()).toBeVisible();
    await expect(page.locator('text=Number of Minutes')).toBeVisible();

    // Default value should be 10
    const input = page.locator('input[type="number"]');
    await expect(input).toHaveValue('10');
  });

  test('user can adjust minute quantity', async ({ page }) => {
    await page.goto('/billing');

    // Open modal
    await page.click('text=Buy More Minutes');

    // Change quantity
    const input = page.locator('input[type="number"]');
    await input.fill('60');

    // Total should update
    await expect(page.locator('text=$30.00').last()).toBeVisible();
  });

  test('user can cancel minute purchase', async ({ page }) => {
    await page.goto('/billing');

    // Open modal
    await page.click('text=Buy More Minutes');

    // Click Cancel
    await page.click('button:has-text("Cancel")');

    // Modal should close
    await expect(page.locator('text=Number of Minutes')).not.toBeVisible();
  });

  /**
   * Note: Full purchase flow testing requires:
   * 1. Backend with billing endpoints
   * 2. User with payment method on file
   * 3. Stripe test mode configured
   */
  test.skip('user can purchase additional minutes', async ({ page }) => {
    await page.goto('/billing');

    // Open modal
    await page.click('text=Buy More Minutes');

    // Set quantity
    const input = page.locator('input[type="number"]');
    await input.fill('60');

    // Click purchase
    await page.click('button:has-text("Purchase for")');

    // Wait for success
    await expect(page.locator('text=Minutes purchased successfully')).toBeVisible({
      timeout: 10000,
    });

    // Usage should update
    await expect(page.locator('text=minutes available')).toBeVisible();
  });

  test('user can view usage on dedicated page', async ({ page }) => {
    await page.goto('/billing/usage');

    // Page should load
    await expect(page.locator('h1:has-text("Usage Dashboard")')).toBeVisible();

    // Usage dashboard component should be visible
    await expect(page.locator('text=Monthly Quota')).toBeVisible();

    // Buy More Minutes button should work
    await page.click('text=Buy More Minutes');
    await expect(page.locator('text=Number of Minutes')).toBeVisible();
  });
});
