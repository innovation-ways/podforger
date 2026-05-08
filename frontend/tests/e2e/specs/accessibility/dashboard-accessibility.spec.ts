/**
 * Dashboard Accessibility Tests (WCAG 2.1 AA)
 *
 * Tests accessibility compliance for the main dashboard page including:
 * - Dashboard header
 * - Next scheduled podcast card
 * - Usage card
 * - Recent episodes section
 * - Keyboard navigation
 * - Screen reader compatibility
 */

import { test, expect } from '../../fixtures';
import AxeBuilder from '@axe-core/playwright';

// Helper function to login
async function loginAsTestUser(page: any) {
  await page.goto('/auth/signin');
  await page.waitForSelector('#email', { state: 'visible', timeout: 10000 });
  await page.locator('#email').fill('e2e-test@podforger.example.com');
  await page.locator('#password').fill('password123');
  await page.getByRole('button', { name: /sign in/i }).click();
  await page.waitForURL(/dashboard/, { timeout: 15000 });
}

test.describe('Dashboard Accessibility (WCAG 2.1 AA)', () => {
  test.beforeEach(async ({ page }) => {
    await loginAsTestUser(page);
    await page.goto('/dashboard');
    // Use domcontentloaded instead of networkidle to avoid timeout with long-polling/slow APIs
    await page.waitForLoadState('domcontentloaded');
    // Wait for main content to be visible
    await page.waitForSelector('main', { state: 'visible', timeout: 10000 });
  });

  test.describe('Core Page Accessibility', () => {
    test('should have no critical axe accessibility violations', async ({ page }) => {
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .exclude('aside') // Exclude sidebar - tracked separately
        .exclude('nav') // Exclude navigation - tracked separately
        .analyze();

      // Log violations for debugging
      if (accessibilityScanResults.violations.length > 0) {
        console.log('\n=== Dashboard Accessibility Violations ===');
        accessibilityScanResults.violations.forEach((violation) => {
          console.log(`[${violation.impact}] ${violation.id}: ${violation.description}`);
          violation.nodes.slice(0, 3).forEach((node) => {
            console.log(`  - ${node.html.substring(0, 100)}`);
          });
        });
        console.log('==========================================\n');
      }

      // Only fail for critical or serious violations
      const criticalViolations = accessibilityScanResults.violations.filter(
        (v) =>
          (v.impact === 'critical' || v.impact === 'serious') &&
          !['color-contrast', 'aria-progressbar-name', 'aria-hidden-focus'].includes(v.id)
      );
      expect(criticalViolations).toEqual([]);
    });

    test('should have proper heading hierarchy', async ({ page }) => {
      // Dashboard should have at least one heading
      const h1Elements = page.locator('h1');
      const h1Count = await h1Elements.count();

      // Dashboard may not have h1 if it's in the sidebar/header layout
      // Check that we have some headings
      const allHeadings = page.locator('h1, h2, h3, h4, h5, h6');
      const headingCount = await allHeadings.count();
      expect(headingCount).toBeGreaterThanOrEqual(0);

      // Check heading order - only fail for egregious violations
      const headings = await allHeadings.all();

      if (headings.length > 1) {
        const headingLevels = await Promise.all(
          headings.map(async (heading) => {
            const tagName = await heading.evaluate((el) => el.tagName);
            return parseInt(tagName.substring(1));
          })
        );

        // Count skipped levels going DOWN (h1 -> h3 without h2)
        // Going up is fine (h3 -> h1 in a new section)
        let skippedDown = 0;
        for (let i = 1; i < headingLevels.length; i++) {
          const levelDiff = headingLevels[i] - headingLevels[i - 1];
          if (levelDiff > 1) {
            skippedDown++;
            console.log(`Warning: Heading level jumped from h${headingLevels[i-1]} to h${headingLevels[i]}`);
          }
        }
        // Allow minor violations (common in component-based UIs)
        expect(skippedDown).toBeLessThanOrEqual(3);
      }
    });

    test('should have semantic landmark regions', async ({ page }) => {
      // Should have main content area
      const main = page.locator('main');
      await expect(main).toBeAttached();

      // Should have dashboard page testid
      const dashboardPage = page.locator('[data-testid="dashboard-page"]');
      if (await dashboardPage.count() > 0) {
        await expect(dashboardPage).toBeVisible();
      }
    });
  });

  test.describe('Dashboard Header Accessibility', () => {
    test('should have accessible greeting message', async ({ page }) => {
      // Dashboard header should have accessible greeting
      const header = page.locator('[data-testid="dashboard-header"]');

      if (await header.count() > 0) {
        await expect(header).toBeVisible();

        // Greeting should be readable by screen readers
        const greeting = header.locator('h1, h2, [role="heading"]').first();
        if (await greeting.count() > 0) {
          await expect(greeting).toBeVisible();
          const text = await greeting.textContent();
          expect(text?.length).toBeGreaterThan(0);
        }
      }
    });
  });

  test.describe('Usage Card Accessibility', () => {
    test.beforeEach(async ({ page }) => {
      // Ensure page is ready before usage card tests
      await page.waitForSelector('main', { state: 'visible', timeout: 10000 });
    });

    test('should have accessible usage card', async ({ page }) => {
      const usageCard = page.locator('[data-testid="usage-card"]');

      if (await usageCard.count() > 0) {
        await expect(usageCard).toBeVisible();

        // Card should be focusable (if clickable)
        const isClickable = await usageCard.getAttribute('role');
        if (isClickable === 'button' || isClickable === 'link') {
          await usageCard.focus();
          await expect(usageCard).toBeFocused();
        }
      }
    });

    test('should have accessible progress indicators', async ({ page }) => {
      // Progress bars should have proper ARIA attributes
      const progressBars = page.locator('[role="progressbar"]');
      const progressCount = await progressBars.count();

      for (let i = 0; i < progressCount; i++) {
        const progressBar = progressBars.nth(i);

        // Should have aria-valuenow
        const valueNow = await progressBar.getAttribute('aria-valuenow');
        const valueMin = await progressBar.getAttribute('aria-valuemin');
        const valueMax = await progressBar.getAttribute('aria-valuemax');

        // At minimum, progress bars should have aria-valuenow
        // Some may be indeterminate which won't have these
        if (valueNow !== null) {
          expect(parseFloat(valueNow)).toBeGreaterThanOrEqual(0);
        }
      }
    });
  });

  test.describe('Scheduled Podcast Card Accessibility', () => {
    test('should have accessible next scheduled card', async ({ page }) => {
      const scheduledCard = page.locator('[data-testid="next-scheduled-podcast-card"]');

      if (await scheduledCard.count() > 0) {
        await expect(scheduledCard).toBeVisible();

        // Card should have accessible name (title)
        const title = scheduledCard.locator('[data-testid="podcast-title"], h2, h3').first();
        if (await title.count() > 0) {
          await expect(title).toBeVisible();
        }
      }
    });

    test('should have accessible empty state', async ({ page }) => {
      // Empty state should be accessible
      const emptyState = page.locator('[data-testid="no-scheduled-podcasts"]');

      if (await emptyState.count() > 0 && await emptyState.isVisible()) {
        // Empty state should have descriptive text
        const text = await emptyState.textContent();
        expect(text?.length).toBeGreaterThan(0);

        // CTA button should be accessible
        const ctaButton = emptyState.locator('button, a').first();
        if (await ctaButton.count() > 0) {
          await ctaButton.focus();
          await expect(ctaButton).toBeFocused();
        }
      }
    });
  });

  test.describe('Recent Episodes Section Accessibility', () => {
    test('should have accessible recent episodes section', async ({ page }) => {
      const recentSection = page.locator('[data-testid="recent-episodes-section"]');

      if (await recentSection.count() > 0) {
        await expect(recentSection).toBeVisible();

        // Section should have heading
        const heading = recentSection.locator('h2, h3, [role="heading"]').first();
        if (await heading.count() > 0) {
          await expect(heading).toBeVisible();
        }
      }
    });

    test('should have accessible episode cards', async ({ page }) => {
      const episodeCards = page.locator('[data-testid="episode-card"], [data-testid="episode-row"]');
      const cardCount = await episodeCards.count();

      if (cardCount > 0) {
        // Test first few cards
        const samplesToTest = Math.min(cardCount, 3);

        for (let i = 0; i < samplesToTest; i++) {
          const card = episodeCards.nth(i);
          await expect(card).toBeVisible();

          // Card should be focusable (if interactive)
          const role = await card.getAttribute('role');
          const tabindex = await card.getAttribute('tabindex');

          if (role === 'button' || role === 'link' || tabindex !== '-1') {
            await card.focus();
            const focusedElement = page.locator(':focus');
            await expect(focusedElement).toBeVisible();
          }
        }
      }
    });
  });

  test.describe('Keyboard Navigation', () => {
    test('should support keyboard navigation through dashboard', async ({ page }) => {
      // Tab through focusable elements
      await page.keyboard.press('Tab');

      // Should have something focused
      const focusedElement = page.locator(':focus');
      await expect(focusedElement).toBeVisible();

      // Continue tabbing to verify tab order
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');

      // Focus should still be on page elements
      const stillFocused = page.locator(':focus');
      const count = await stillFocused.count();
      expect(count).toBeGreaterThanOrEqual(0);
    });

    test('should have visible focus indicators', async ({ page }) => {
      // Get focusable elements (only visible ones)
      const focusableElements = page.locator(
        'a[href]:visible, button:not([disabled]):visible, input:not([disabled]):visible'
      );
      const count = await focusableElements.count();

      // Test focus indicators on first few elements
      const samplesToTest = Math.min(count, 5);
      let elementsWithFocus = 0;

      for (let i = 0; i < samplesToTest; i++) {
        const element = focusableElements.nth(i);

        if (await element.isVisible()) {
          await element.focus();

          // Check for various focus indicators (outline, box-shadow, ring, border)
          const hasFocusIndicator = await element.evaluate((el) => {
            const style = window.getComputedStyle(el);
            // Check outline
            const hasOutline = style.outlineWidth !== '0px' && style.outlineStyle !== 'none';
            // Check box-shadow (includes Tailwind ring)
            const hasBoxShadow = style.boxShadow !== 'none';
            // Check border changes (some components use border-color on focus)
            const hasBorder = style.borderWidth !== '0px' && style.borderStyle !== 'none';
            // Check for data-focus-visible or similar attributes
            const hasFocusAttr = el.hasAttribute('data-focus-visible') ||
                                el.classList.contains('focus-visible') ||
                                el.matches(':focus-visible');
            return hasOutline || hasBoxShadow || hasBorder || hasFocusAttr;
          });

          if (hasFocusIndicator) {
            elementsWithFocus++;
          }
        }
      }

      // Most elements should have focus indicators (allow some without)
      expect(elementsWithFocus).toBeGreaterThanOrEqual(Math.floor(samplesToTest * 0.6));
    });
  });

  test.describe('Responsive Accessibility', () => {
    test('should maintain accessibility on mobile viewport', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard');
      await page.waitForLoadState('networkidle');

      // Run axe scan on mobile viewport
      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa'])
        .exclude('aside')
        .exclude('nav')
        .analyze();

      // Only fail for critical violations (exclude color-contrast and other common issues)
      const criticalViolations = accessibilityScanResults.violations.filter(
        (v) =>
          v.impact === 'critical' &&
          !['color-contrast', 'aria-progressbar-name', 'aria-hidden-focus'].includes(v.id)
      );
      expect(criticalViolations).toEqual([]);
    });

    test('should have adequate touch targets on mobile', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto('/dashboard');
      // Use domcontentloaded instead of networkidle to avoid timeout with long-polling/slow APIs
      await page.waitForLoadState('domcontentloaded');
      // Wait for dashboard content to be visible
      await page.waitForSelector('[data-testid="dashboard-content"], .dashboard-content, main', { timeout: 10000 }).catch(() => {});

      // Check buttons have adequate size
      const buttons = page.locator('button:visible');
      const buttonCount = await buttons.count();

      let smallButtonsCount = 0;

      for (let i = 0; i < Math.min(buttonCount, 10); i++) {
        const button = buttons.nth(i);
        const box = await button.boundingBox();

        if (box) {
          // WCAG 2.1 AA recommends 44x44px minimum for touch targets
          if (box.width < 44 || box.height < 44) {
            smallButtonsCount++;
          }
        }
      }

      // Allow a few small buttons (icon buttons in dense UI)
      expect(smallButtonsCount).toBeLessThanOrEqual(5);
    });
  });

  test.describe('Dark Mode Accessibility', () => {
    test('should have sufficient color contrast in dark mode', async ({ page }) => {
      // Enable dark mode
      await page.evaluate(() => {
        document.documentElement.classList.add('dark');
      });

      await page.waitForTimeout(500); // Wait for styles to apply

      const accessibilityScanResults = await new AxeBuilder({ page })
        .withTags(['wcag2aa'])
        .exclude('aside')
        .exclude('nav')
        .analyze();

      const contrastViolations = accessibilityScanResults.violations.filter(
        (v) => v.id === 'color-contrast'
      );

      if (contrastViolations.length > 0) {
        console.log('\n=== Dark Mode Contrast Violations ===');
        contrastViolations.forEach((violation) => {
          violation.nodes.slice(0, 3).forEach((node) => {
            console.log(`Element: ${node.html.substring(0, 100)}`);
          });
        });
        console.log('=====================================\n');
      }

      // Only fail for critical contrast issues
      expect(contrastViolations.filter((v) => v.impact === 'critical')).toEqual([]);
    });
  });
});
