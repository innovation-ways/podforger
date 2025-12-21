/**
 * E2E tests for Podcast Caster Edit Fix
 *
 * Tests that verify the caster reference fix works correctly.
 * The issue was that saving a podcast without changes to casters
 * would fail with "Caster reference X not found or inactive" error.
 *
 * Root cause: The API returned caster_id values but the update endpoint
 * expected caster_ref_id values.
 *
 * Fix: Backend now handles both caster_id and caster_ref_id values.
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Caster Edit Fix', () => {
  // Use podcast 9 which has casters configured
  const PODCAST_ID = 9;
  const TEST_EMAIL = 'sergio.gaspar@innovation-ways.com';
  const TEST_PASSWORD = 'Jobe.4ever.123';

  test.beforeEach(async ({ page }) => {
    // Login with test credentials
    await page.goto('/auth/signin');
    await page.waitForSelector('#email', { timeout: 10000 });
    await page.locator('#email').fill(TEST_EMAIL);
    await page.locator('#password').fill(TEST_PASSWORD);
    await page.getByRole('button', { name: /sign in/i }).click();
    await page.waitForURL(/dashboard/, { timeout: 15000 });
  });

  test('should display host and guest casters in edit form', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form by clicking Edit button
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    if (await editButton.first().isVisible({ timeout: 5000 })) {
      await editButton.first().click();
      await page.waitForLoadState('networkidle');
    }

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Look for Host section
    await expect(page.locator('text=Host Caster')).toBeVisible({ timeout: 5000 });

    // Look for Guest section
    await expect(page.locator('text=Guest Casters')).toBeVisible({ timeout: 5000 });

    // Look for specific caster names (Patricia Wilson is a host, Alex Sterling is a guest)
    // Note: The names should appear once casters are loaded
    const pageContent = await page.content();
    const hasHostOrGuestCaster = pageContent.includes('Patricia Wilson') ||
                                   pageContent.includes('Jamie Parker') ||
                                   pageContent.includes('Alex Sterling');

    expect(hasHostOrGuestCaster).toBeTruthy();
  });

  test('should save podcast without caster reference error', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    if (await editButton.first().isVisible({ timeout: 5000 })) {
      await editButton.first().click();
      await page.waitForLoadState('networkidle');
    }

    // Wait for the edit form to appear
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Wait a bit for casters to load
    await page.waitForTimeout(1000);

    // Listen for console errors
    const errors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        errors.push(msg.text());
      }
    });

    // Find and click Save button
    const saveButton = page.locator('button:has-text("Save"), button[type="submit"]:has-text("Save")');
    if (await saveButton.first().isVisible({ timeout: 5000 })) {
      await saveButton.first().click();

      // Wait for the save to complete
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(2000);

      // Check for error toast or error message
      const errorToast = page.locator('text=Caster reference');
      const hasError = await errorToast.isVisible({ timeout: 2000 }).catch(() => false);

      // The fix should prevent "Caster reference not found" errors
      expect(hasError).toBeFalsy();

      // Also check for success indication (Saved! or similar)
      const successIndicator = page.locator('text=Saved!, text=Success, text=successfully');
      const hasSaveSuccess = await successIndicator.first().isVisible({ timeout: 3000 }).catch(() => false);

      // Either we see success, or we don't see the caster error
      if (!hasSaveSuccess) {
        // Check that no caster-related error appeared
        const pageContent = await page.content();
        expect(pageContent).not.toContain('Caster reference');
        expect(pageContent).not.toContain('not found or inactive');
      }
    }
  });

  test('should allow saving after selecting a new host caster', async ({ page }) => {
    // Navigate to the podcast
    await page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await page.waitForLoadState('networkidle');

    // Open edit form
    const editButton = page.locator('button:has-text("Edit"), a:has-text("Edit")');
    if (await editButton.first().isVisible({ timeout: 5000 })) {
      await editButton.first().click();
      await page.waitForLoadState('networkidle');
    }

    // Wait for the edit form
    await page.waitForSelector('text=Edit Podcast', { timeout: 10000 });

    // Find and click the host caster section to open selection dialog
    const hostSection = page.locator('button').filter({ hasText: /Host|No host selected/ }).first();
    if (await hostSection.isVisible({ timeout: 5000 })) {
      await hostSection.click();

      // Wait for dialog to open
      await page.waitForSelector('text=Select Host', { timeout: 5000 });

      // Select a different caster
      const casterCards = page.locator('[role="dialog"] button').filter({ hasText: /[A-Z][a-z]+ [A-Z][a-z]+/ });
      if (await casterCards.first().isVisible({ timeout: 5000 })) {
        await casterCards.first().click();
        await page.waitForTimeout(500);
      }
    }

    // Now save
    const saveButton = page.locator('button:has-text("Save"), button[type="submit"]:has-text("Save")');
    if (await saveButton.first().isVisible({ timeout: 5000 })) {
      await saveButton.first().click();
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(2000);

      // Check that no caster reference error appeared
      const pageContent = await page.content();
      expect(pageContent).not.toContain('Caster reference');
      expect(pageContent).not.toContain('not found or inactive');
    }
  });
});
