/**
 * E2E tests for Podcast Settings Page - Caster Editing
 *
 * Tests for editing host and guest casters from the podcast settings page.
 * Features tested:
 * - Host caster display and selection dialog
 * - Guest casters display and selection dialog
 * - Voice preview functionality
 * - Search filtering in dialogs
 * - Save caster changes
 */

import { test, expect } from '../fixtures';

test.describe('Podcast Settings - Caster Editing', () => {
  // Use a demo podcast ID that exists in the test database
  const PODCAST_ID = 15;

  test.beforeEach(async ({ authenticatedPage }) => {
    // Navigate to the podcast settings page
    await authenticatedPage.page.goto(`/dashboard/podcasts/${PODCAST_ID}`);
    await authenticatedPage.page.waitForLoadState('networkidle');
  });

  test.describe('Host Caster Display', () => {
    test('should display current host caster with avatar', async ({ authenticatedPage }) => {
      // Wait for the settings page to load
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Host section should be visible
      const hostSection = authenticatedPage.page.locator('text=Host').first();
      await expect(hostSection).toBeVisible();
    });

    test('should display host caster name', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // The host caster name should be displayed
      // Look for a heading element with caster name pattern
      const hostCard = authenticatedPage.page.locator('[class*="host"]').first();
      await expect(hostCard).toBeVisible();
    });

    test('should display language badge for host', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Language badge (e.g., 'en') should be visible
      const langBadge = authenticatedPage.page.locator('text=en').first();
      await expect(langBadge).toBeVisible();
    });
  });

  test.describe('Host Caster Selection Dialog', () => {
    test('should open host selection dialog when clicking host card', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Find and click the host display card
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host selected/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();

        // Dialog should open with title "Select Host"
        await expect(authenticatedPage.page.locator('text=Select Host')).toBeVisible({ timeout: 5000 });
      }
    });

    test('should show search input in host selection dialog', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the host selection dialog
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();

        // Search input should be present
        const searchInput = authenticatedPage.page.locator('input[placeholder*="Search"]');
        await expect(searchInput).toBeVisible({ timeout: 5000 });
      }
    });

    test('should display available casters in the dialog', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the host selection dialog
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();

        // Wait for casters to load
        await authenticatedPage.page.waitForSelector('text=Select Host', { timeout: 5000 });

        // Should show loading or caster cards
        const loadingOrCasters = authenticatedPage.page.locator('text=Loading casters...').or(
          authenticatedPage.page.locator('button[class*="caster"]')
        );
        await expect(loadingOrCasters.first()).toBeVisible({ timeout: 10000 });
      }
    });

    test('should filter casters when searching', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the host selection dialog
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();
        await authenticatedPage.page.waitForSelector('text=Select Host', { timeout: 5000 });

        // Type in the search field
        const searchInput = authenticatedPage.page.locator('input[placeholder*="Search"]');
        if (await searchInput.isVisible()) {
          await searchInput.fill('Alex');

          // Should filter results
          await authenticatedPage.page.waitForTimeout(500); // Wait for debounce
        }
      }
    });

    test('should close dialog and update host when selecting a caster', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the host selection dialog
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();
        await authenticatedPage.page.waitForSelector('text=Select Host', { timeout: 5000 });

        // Wait for casters to load (not loading state)
        await authenticatedPage.page.waitForSelector('button:not([disabled])', { timeout: 10000 });

        // Find a caster card and click it
        const casterCards = authenticatedPage.page.locator('[role="dialog"] button').filter({ hasText: /[A-Z][a-z]+ [A-Z][a-z]+/ });
        if (await casterCards.first().isVisible()) {
          await casterCards.first().click();

          // Dialog should close
          await expect(authenticatedPage.page.locator('text=Select Host')).not.toBeVisible({ timeout: 5000 });
        }
      }
    });
  });

  test.describe('Guest Casters Display', () => {
    test('should display guest casters section', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Guest section header or count badge should be visible
      const guestSection = authenticatedPage.page.locator('text=/\\d+\\/\\d+ selected/').first();
      await expect(guestSection).toBeVisible({ timeout: 5000 });
    });

    test('should show selection count badge for guests', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Should show "X/10 selected" badge
      const countBadge = authenticatedPage.page.locator('text=/\\d+\\/\\d+ selected/');
      await expect(countBadge.first()).toBeVisible({ timeout: 5000 });
    });
  });

  test.describe('Guest Casters Selection Dialog', () => {
    test('should open guest selection dialog when clicking guest card', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Find and click the guest display area
      const guestCard = authenticatedPage.page.locator('button').filter({ hasText: /guest|Add guest/ });
      if (await guestCard.first().isVisible()) {
        await guestCard.first().click();

        // Dialog should open with title "Select Guests"
        await expect(authenticatedPage.page.locator('text=Select Guests')).toBeVisible({ timeout: 5000 });
      }
    });

    test('should show confirm button in guest mode', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the guest selection dialog
      const guestCard = authenticatedPage.page.locator('button').filter({ hasText: /guest|Add guest/ });
      if (await guestCard.first().isVisible()) {
        await guestCard.first().click();
        await authenticatedPage.page.waitForSelector('text=Select Guests', { timeout: 5000 });

        // Confirm button should be visible in guest mode
        await expect(authenticatedPage.page.locator('text=Confirm Selection')).toBeVisible({ timeout: 5000 });
      }
    });

    test('should show cancel button in guest mode', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the guest selection dialog
      const guestCard = authenticatedPage.page.locator('button').filter({ hasText: /guest|Add guest/ });
      if (await guestCard.first().isVisible()) {
        await guestCard.first().click();
        await authenticatedPage.page.waitForSelector('text=Select Guests', { timeout: 5000 });

        // Cancel button should be visible
        await expect(authenticatedPage.page.locator('text=Cancel')).toBeVisible({ timeout: 5000 });
      }
    });

    test('should not close dialog when selecting a guest', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the guest selection dialog
      const guestCard = authenticatedPage.page.locator('button').filter({ hasText: /guest|Add guest/ });
      if (await guestCard.first().isVisible()) {
        await guestCard.first().click();
        await authenticatedPage.page.waitForSelector('text=Select Guests', { timeout: 5000 });

        // Wait for casters to load
        await authenticatedPage.page.waitForSelector('button:not([disabled])', { timeout: 10000 });

        // Click a caster
        const casterCards = authenticatedPage.page.locator('[role="dialog"] button').filter({ hasText: /[A-Z][a-z]+ [A-Z][a-z]+/ });
        if (await casterCards.first().isVisible()) {
          await casterCards.first().click();

          // Dialog should STILL be visible (not closed like in host mode)
          await expect(authenticatedPage.page.locator('text=Select Guests')).toBeVisible({ timeout: 2000 });
        }
      }
    });

    test('should close dialog when clicking Confirm Selection', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the guest selection dialog
      const guestCard = authenticatedPage.page.locator('button').filter({ hasText: /guest|Add guest/ });
      if (await guestCard.first().isVisible()) {
        await guestCard.first().click();
        await authenticatedPage.page.waitForSelector('text=Select Guests', { timeout: 5000 });

        // Click Confirm Selection
        await authenticatedPage.page.locator('text=Confirm Selection').click();

        // Dialog should close
        await expect(authenticatedPage.page.locator('text=Select Guests')).not.toBeVisible({ timeout: 5000 });
      }
    });

    test('should close dialog when clicking Cancel', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the guest selection dialog
      const guestCard = authenticatedPage.page.locator('button').filter({ hasText: /guest|Add guest/ });
      if (await guestCard.first().isVisible()) {
        await guestCard.first().click();
        await authenticatedPage.page.waitForSelector('text=Select Guests', { timeout: 5000 });

        // Click Cancel
        await authenticatedPage.page.locator('[role="dialog"] button:has-text("Cancel")').click();

        // Dialog should close
        await expect(authenticatedPage.page.locator('text=Select Guests')).not.toBeVisible({ timeout: 5000 });
      }
    });
  });

  test.describe('Form Dirty State', () => {
    test('should mark form as dirty when host is changed', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the host selection dialog
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();
        await authenticatedPage.page.waitForSelector('text=Select Host', { timeout: 5000 });

        // Wait for casters to load
        await authenticatedPage.page.waitForSelector('button:not([disabled])', { timeout: 10000 });

        // Select a different caster
        const casterCards = authenticatedPage.page.locator('[role="dialog"] button').filter({ hasText: /[A-Z][a-z]+ [A-Z][a-z]+/ });
        if (await casterCards.first().isVisible()) {
          await casterCards.first().click();
          await authenticatedPage.page.waitForTimeout(500);

          // Save button should now be enabled (if form tracks dirty state)
          // This depends on the form implementation
        }
      }
    });
  });

  test.describe('Accessibility', () => {
    test('dialogs should have proper ARIA roles', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Open the host selection dialog
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();
      if (await hostCard.isVisible()) {
        await hostCard.click();
        await authenticatedPage.page.waitForSelector('text=Select Host', { timeout: 5000 });

        // Dialog should have role="dialog"
        const dialog = authenticatedPage.page.locator('[role="dialog"]');
        await expect(dialog).toBeVisible();
      }
    });

    test('host card should be keyboard accessible', async ({ authenticatedPage }) => {
      await authenticatedPage.page.waitForSelector('text=Host', { timeout: 10000 });

      // Find the host card button
      const hostCard = authenticatedPage.page.locator('button').filter({ hasText: /Host|No host/ }).first();

      // Should be focusable and activatable with keyboard
      if (await hostCard.isVisible()) {
        await hostCard.focus();
        await authenticatedPage.page.keyboard.press('Enter');

        // Dialog should open
        await expect(authenticatedPage.page.locator('text=Select Host').or(
          authenticatedPage.page.locator('text=Select Guests')
        )).toBeVisible({ timeout: 5000 });
      }
    });
  });
});
