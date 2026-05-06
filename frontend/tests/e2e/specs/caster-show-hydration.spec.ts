/**
 * E2E tests for Caster Show Page Hydration
 *
 * Regression tests for the hydration error fix in CasterShow component.
 * The fix adds component="div" to Typography in InfoRow to allow nested
 * block-level elements (Chip, Box) without causing React hydration errors.
 *
 * Issue: In HTML, <div> cannot be a descendant of <p>.
 * Fix: InfoRow uses Typography with component="div" instead of default <p>.
 */

import { test, expect } from '../fixtures';

test.describe('Caster Show Page - Hydration Error Prevention', () => {
  test.beforeEach(async ({ page, login, db }) => {
    // Create and login as admin user (required for admin panel access)
    const baseEmail = `caster-hydration-${Date.now()}-${Math.random().toString(36).substring(7)}@test.com`;
    const password = 'password123';
    // Use the actual email from the created user (may be prefixed in dev mode with 'e2e-dev-')
    const user = await db.createVerifiedUser(baseEmail, password, { tier: 'pro', role: 'admin' });
    await login(user.email, password);
  });

  test('should render caster show page without hydration errors', async ({ page }) => {
    // Collect console errors
    const consoleErrors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    // Navigate to admin casters list
    await page.goto('/admin#/casters');
    await page.waitForLoadState('networkidle');

    // Wait for React Admin to initialize and caster list to load
    await page.waitForTimeout(2000);

    // Check if there are any casters in the list
    const hasTable = await page.locator('table').isVisible().catch(() => false);
    const detailsLink = page.locator('a:has-text("Details")').first();
    const hasDetails = await detailsLink.isVisible({ timeout: 5000 }).catch(() => false);

    if (!hasTable || !hasDetails) {
      // Skip test if no casters are available (seed data not present)
      test.skip(!hasTable || !hasDetails, 'No casters in database - skipping test');
      return;
    }

    // Click on the first caster's Details link
    await detailsLink.click();

    // Wait for caster show page to load
    await page.waitForURL(/\/admin#\/casters\/\d+\/show/);
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1000);

    // Verify the page loaded correctly
    await expect(page.locator('text=Voice Configuration')).toBeVisible({ timeout: 5000 });

    // Check for hydration errors in console
    const hydrationErrors = consoleErrors.filter(error =>
      error.includes('cannot be a descendant') ||
      error.includes('cannot contain a nested') ||
      error.includes('hydration')
    );

    // Should have no hydration errors
    expect(hydrationErrors).toHaveLength(0);
  });

  test('should display voice configuration with Chip component', async ({ page }) => {
    // Navigate to admin casters list
    await page.goto('/admin#/casters');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Check if there are any casters
    const detailsLink = page.locator('a:has-text("Details")').first();
    const hasDetails = await detailsLink.isVisible({ timeout: 5000 }).catch(() => false);

    if (!hasDetails) {
      test.skip(!hasDetails, 'No casters in database - skipping test');
      return;
    }

    // Click on the first caster's Details link
    await detailsLink.click();

    // Wait for caster show page
    await page.waitForURL(/\/admin#\/casters\/\d+\/show/);
    await page.waitForLoadState('networkidle');

    // Verify Voice Configuration section
    await expect(page.locator('text=Voice Configuration')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=Voice File')).toBeVisible({ timeout: 5000 });

    // Voice File value should be displayed (contains Chip with voice filename)
    const voiceFileRow = page.locator('text=Voice File').locator('xpath=..');
    await expect(voiceFileRow).toBeVisible();
  });

  test('should display speed and pitch with Box components', async ({ page }) => {
    // Navigate to admin casters list
    await page.goto('/admin#/casters');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Check if there are any casters
    const detailsLink = page.locator('a:has-text("Details")').first();
    const hasDetails = await detailsLink.isVisible({ timeout: 5000 }).catch(() => false);

    if (!hasDetails) {
      test.skip(!hasDetails, 'No casters in database - skipping test');
      return;
    }

    // Click on the first caster's Details link
    await detailsLink.click();

    // Wait for caster show page
    await page.waitForURL(/\/admin#\/casters\/\d+\/show/);
    await page.waitForLoadState('networkidle');

    // Verify Speed and Pitch sections are visible
    // These contain Box components with icons
    await expect(page.locator('text=Speed')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=Pitch')).toBeVisible({ timeout: 5000 });

    // Verify percentage values are displayed
    await expect(page.locator('text=/\\d+%/').first()).toBeVisible();
  });

  test('should display all caster detail sections', async ({ page }) => {
    // Navigate to admin casters list
    await page.goto('/admin#/casters');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Check if there are any casters
    const detailsLink = page.locator('a:has-text("Details")').first();
    const hasDetails = await detailsLink.isVisible({ timeout: 5000 }).catch(() => false);

    if (!hasDetails) {
      test.skip(!hasDetails, 'No casters in database - skipping test');
      return;
    }

    // Click on the first caster's Details link
    await detailsLink.click();

    // Wait for caster show page
    await page.waitForURL(/\/admin#\/casters\/\d+\/show/);
    await page.waitForLoadState('networkidle');

    // Verify all sections are present
    await expect(page.locator('text=Voice Configuration')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=Biography')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=Personality Traits')).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=Expertise Areas')).toBeVisible({ timeout: 5000 });
  });

  test('should render caster header with chips', async ({ page }) => {
    // Navigate to admin casters list
    await page.goto('/admin#/casters');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Check if there are any casters
    const detailsLink = page.locator('a:has-text("Details")').first();
    const hasDetails = await detailsLink.isVisible({ timeout: 5000 }).catch(() => false);

    if (!hasDetails) {
      test.skip(!hasDetails, 'No casters in database - skipping test');
      return;
    }

    // Click on the first caster's Details link
    await detailsLink.click();

    // Wait for caster show page
    await page.waitForURL(/\/admin#\/casters\/\d+\/show/);
    await page.waitForLoadState('networkidle');

    // Header should contain role chip (host/guest)
    const roleChip = page.locator('.MuiChip-root').filter({ hasText: /(host|guest)/i }).first();
    await expect(roleChip).toBeVisible({ timeout: 5000 });

    // Header should contain active status chip
    const statusChip = page.locator('.MuiChip-root').filter({ hasText: /(Active|Inactive)/i }).first();
    await expect(statusChip).toBeVisible({ timeout: 5000 });
  });

  test('should navigate back to list without errors', async ({ page }) => {
    // Collect console errors
    const consoleErrors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });

    // Navigate to caster list
    await page.goto('/admin#/casters');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000);

    // Check if there are any casters
    const detailsLink = page.locator('a:has-text("Details")').first();
    const hasDetails = await detailsLink.isVisible({ timeout: 5000 }).catch(() => false);

    if (!hasDetails) {
      test.skip(!hasDetails, 'No casters in database - skipping test');
      return;
    }

    await detailsLink.click();

    await page.waitForURL(/\/admin#\/casters\/\d+\/show/);
    await page.waitForLoadState('networkidle');

    // Click back to list
    const backButton = page.locator('a:has-text("Back to List")');
    await expect(backButton).toBeVisible({ timeout: 5000 });
    await backButton.click();

    // Should be back on casters list
    await page.waitForURL(/\/admin#\/casters$/);
    await page.waitForTimeout(1000);

    // Check for any critical errors during navigation
    const criticalErrors = consoleErrors.filter(error =>
      error.includes('cannot be a descendant') ||
      error.includes('cannot contain a nested')
    );
    expect(criticalErrors).toHaveLength(0);
  });
});
